import csv
import io
import logging
from typing import Optional

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Query, Session

from app.core.exceptions import DuplicateEmailError, EmployeeNotFoundError
from app.models.employee import Employee
from app.schemas.employee import EmployeeCreate, EmployeeUpdate

logger = logging.getLogger(__name__)


def _apply_filters(
    query: Query,
    department: Optional[str] = None,
    designation: Optional[str] = None,
) -> Query:
    """Apply optional case-insensitive department and designation filters."""
    if department and department.strip():
        query = query.filter(Employee.department.ilike(department.strip()))
    if designation and designation.strip():
        query = query.filter(Employee.designation.ilike(designation.strip()))
    return query


def create_employee(db: Session, payload: EmployeeCreate) -> Employee:
    """Create a new employee record while enforcing email uniqueness."""
    normalized_email = str(payload.email).lower()
    existing = (
        db.query(Employee)
        .filter(func.lower(Employee.email) == normalized_email)
        .first()
    )
    if existing:
        logger.warning("Duplicate email rejected on create: %s", normalized_email)
        raise DuplicateEmailError(normalized_email)

    employee = Employee(
        name=payload.name,
        email=normalized_email,
        department=payload.department,
        designation=payload.designation,
        salary=payload.salary,
        joining_date=payload.joining_date,
    )
    db.add(employee)
    try:
        db.commit()
        db.refresh(employee)
    except IntegrityError as exc:
        db.rollback()
        logger.warning("Database integrity error on employee create: %s", exc)
        raise DuplicateEmailError(normalized_email) from exc

    logger.info("Created employee id=%s email=%s", employee.id, employee.email)
    return employee


def list_employees(
    db: Session,
    page: int = 1,
    page_size: int = 10,
    department: Optional[str] = None,
    designation: Optional[str] = None,
) -> tuple[list[Employee], int]:
    """Retrieve a paginated list of employees matching optional filters."""
    query = _apply_filters(db.query(Employee), department=department, designation=designation)
    total = query.count()
    items = (
        query.order_by(Employee.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total


def get_employee_by_id(db: Session, employee_id: int) -> Employee:
    """Retrieve a single employee by ID or raise EmployeeNotFoundError."""
    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if not employee:
        logger.info("Employee not found id=%s", employee_id)
        raise EmployeeNotFoundError(employee_id)
    return employee


def update_employee(
    db: Session,
    employee_id: int,
    payload: EmployeeUpdate,
) -> Employee:
    """Update an existing employee's details while preserving email uniqueness."""
    employee = get_employee_by_id(db, employee_id)
    update_data = payload.model_dump(exclude_unset=True)

    if "email" in update_data:
        normalized_email = str(update_data["email"]).lower()
        conflict = (
            db.query(Employee)
            .filter(
                func.lower(Employee.email) == normalized_email,
                Employee.id != employee_id,
            )
            .first()
        )
        if conflict:
            logger.warning(
                "Duplicate email rejected on update id=%s email=%s",
                employee_id,
                normalized_email,
            )
            raise DuplicateEmailError(normalized_email)
        update_data["email"] = normalized_email

    for field, value in update_data.items():
        setattr(employee, field, value)

    try:
        db.commit()
        db.refresh(employee)
    except IntegrityError as exc:
        db.rollback()
        logger.warning("Database integrity error on employee update id=%s: %s", employee_id, exc)
        raise DuplicateEmailError(update_data.get("email", employee.email)) from exc

    logger.info("Updated employee id=%s", employee.id)
    return employee


def delete_employee(db: Session, employee_id: int) -> None:
    """Delete an employee by ID or raise EmployeeNotFoundError."""
    employee = get_employee_by_id(db, employee_id)
    db.delete(employee)
    db.commit()
    logger.info("Deleted employee id=%s", employee_id)


def export_employees_csv(
    db: Session,
    department: Optional[str] = None,
    designation: Optional[str] = None,
) -> str:
    """Export matching employee records as a CSV-formatted string."""
    query = _apply_filters(db.query(Employee), department=department, designation=designation)
    employees = query.order_by(Employee.id.asc()).all()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "id",
            "name",
            "email",
            "department",
            "designation",
            "salary",
            "joining_date",
            "created_at",
            "updated_at",
        ]
    )
    for emp in employees:
        writer.writerow(
            [
                emp.id,
                emp.name,
                emp.email,
                emp.department,
                emp.designation,
                f"{emp.salary:.2f}",
                emp.joining_date.isoformat(),
                emp.created_at.isoformat() if emp.created_at else "",
                emp.updated_at.isoformat() if emp.updated_at else "",
            ]
        )

    logger.info("Exported %s employee record(s) to CSV", len(employees))
    return buffer.getvalue()
