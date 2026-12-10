import math
from typing import Optional

from fastapi import APIRouter, Depends, Path, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.employee import (
    DeleteEmployeeResponse,
    EmployeeCreate,
    EmployeeResponse,
    EmployeeUpdate,
    PaginatedEmployeeResponse,
)
from app.services import employee_service

router = APIRouter(prefix="/employees", tags=["Employees"])


@router.post(
    "",
    response_model=EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new employee",
)
def create_employee(
    payload: EmployeeCreate,
    db: Session = Depends(get_db),
) -> EmployeeResponse:
    """Create a new employee record."""
    employee = employee_service.create_employee(db=db, payload=payload)
    return EmployeeResponse.model_validate(employee)


@router.get(
    "",
    response_model=PaginatedEmployeeResponse,
    summary="Retrieve all employees with pagination and filtering",
)
def list_employees(
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(10, ge=1, le=100, description="Number of records per page"),
    department: Optional[str] = Query(None, description="Filter by department"),
    designation: Optional[str] = Query(None, description="Filter by designation"),
    db: Session = Depends(get_db),
) -> PaginatedEmployeeResponse:
    """Retrieve paginated employees, optionally filtered by department and designation."""
    items, total = employee_service.list_employees(
        db=db,
        page=page,
        page_size=page_size,
        department=department,
        designation=designation,
    )
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return PaginatedEmployeeResponse(
        items=[EmployeeResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


# Registered before /{employee_id} so 'export' is not matched as an integer ID.
@router.get(
    "/export",
    summary="Export employee records to CSV",
    responses={
        200: {
            "content": {"text/csv": {}},
            "description": "CSV file containing employee records",
        }
    },
)
def export_employees(
    department: Optional[str] = Query(None, description="Optional department filter"),
    designation: Optional[str] = Query(None, description="Optional designation filter"),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """Export matching employee records as a downloadable CSV file."""
    csv_data = employee_service.export_employees_csv(
        db=db,
        department=department,
        designation=designation,
    )
    return StreamingResponse(
        iter([csv_data]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="employees.csv"'},
    )


@router.get(
    "/{employee_id}",
    response_model=EmployeeResponse,
    summary="Retrieve a specific employee",
)
def get_employee(
    employee_id: int = Path(..., ge=1, description="Employee ID"),
    db: Session = Depends(get_db),
) -> EmployeeResponse:
    """Retrieve a single employee by ID."""
    employee = employee_service.get_employee_by_id(db=db, employee_id=employee_id)
    return EmployeeResponse.model_validate(employee)


@router.put(
    "/{employee_id}",
    response_model=EmployeeResponse,
    summary="Update employee details",
)
def update_employee(
    payload: EmployeeUpdate,
    employee_id: int = Path(..., ge=1, description="Employee ID"),
    db: Session = Depends(get_db),
) -> EmployeeResponse:
    """Update an existing employee's details."""
    employee = employee_service.update_employee(
        db=db,
        employee_id=employee_id,
        payload=payload,
    )
    return EmployeeResponse.model_validate(employee)


@router.delete(
    "/{employee_id}",
    response_model=DeleteEmployeeResponse,
    summary="Delete an employee",
)
def delete_employee(
    employee_id: int = Path(..., ge=1, description="Employee ID"),
    db: Session = Depends(get_db),
) -> DeleteEmployeeResponse:
    """Delete an employee record by ID."""
    employee_service.delete_employee(db=db, employee_id=employee_id)
    return DeleteEmployeeResponse(
        message=f"Employee with id {employee_id} deleted successfully.",
        id=employee_id,
    )
