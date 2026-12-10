from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


def _strip_non_empty(value: str, field_name: str) -> str:
    """Trim whitespace and ensure the resulting string is non-empty."""
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} cannot be blank or whitespace only.")
    return cleaned


class EmployeeBase(BaseModel):
    """Shared validation fields for employee payloads."""

    name: str = Field(..., min_length=1, max_length=255, examples=["Alice Johnson"])
    email: EmailStr = Field(..., max_length=255, examples=["alice.johnson@company.com"])
    department: str = Field(..., min_length=1, max_length=100, examples=["Engineering"])
    designation: str = Field(..., min_length=1, max_length=100, examples=["Backend Engineer"])
    salary: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2, examples=["85000.00"])
    joining_date: date = Field(..., examples=["2024-03-15"])

    @field_validator("name", "department", "designation")
    @classmethod
    def validate_non_empty_strings(cls, value: str, info: Any) -> str:
        return _strip_non_empty(value, info.field_name)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class EmployeeCreate(EmployeeBase):
    """Schema for creating a new employee."""
    pass


class EmployeeUpdate(BaseModel):
    """Schema for updating an existing employee (supports full or partial fields)."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=255, examples=["Alice Johnson"])
    email: Optional[EmailStr] = Field(default=None, max_length=255, examples=["alice.johnson@company.com"])
    department: Optional[str] = Field(default=None, min_length=1, max_length=100, examples=["Engineering"])
    designation: Optional[str] = Field(default=None, min_length=1, max_length=100, examples=["Senior Engineer"])
    salary: Optional[Decimal] = Field(default=None, gt=0, max_digits=12, decimal_places=2, examples=["95000.00"])
    joining_date: Optional[date] = Field(default=None, examples=["2024-03-15"])

    @model_validator(mode="before")
    @classmethod
    def reject_explicit_nulls(cls, data: Any) -> Any:
        if isinstance(data, dict):
            for key, val in data.items():
                if val is None and key in cls.model_fields:
                    raise ValueError(f"Field '{key}' cannot be null.")
        return data

    @field_validator("name", "department", "designation")
    @classmethod
    def validate_non_empty_strings(cls, value: Optional[str], info: Any) -> Optional[str]:
        if value is None:
            return value
        return _strip_non_empty(value, info.field_name)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: Optional[EmailStr]) -> Optional[str]:
        if value is None:
            return value
        return str(value).strip().lower()

    @model_validator(mode="after")
    def ensure_at_least_one_field(self) -> "EmployeeUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided for update.")
        return self


class EmployeeResponse(BaseModel):
    """Schema returned for employee records."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    department: str
    designation: str
    salary: Decimal
    joining_date: date
    created_at: datetime
    updated_at: datetime


class PaginatedEmployeeResponse(BaseModel):
    """Paginated response wrapper for employee listings."""

    items: list[EmployeeResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class DeleteEmployeeResponse(BaseModel):
    """Response returned after deleting an employee."""

    message: str
    id: int


class HealthResponse(BaseModel):
    """Response schema for the /health endpoint."""

    status: str
    database: str
    detail: Optional[str] = None
