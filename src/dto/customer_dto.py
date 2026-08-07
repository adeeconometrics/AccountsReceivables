"""Customer DTOs for the AR module."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from src.dataenum import CustomerStatusEnum
from src.dto.validators import OptionalNonEmptyStr, OptionalStrippedStr, RequiredNonEmptyStr


class CustomerCreateDto(BaseModel):
    """Request DTO for creating a customer."""

    code: RequiredNonEmptyStr
    name: RequiredNonEmptyStr
    tin: OptionalStrippedStr = None
    address: OptionalStrippedStr = None
    contact_number: OptionalStrippedStr = None
    email: OptionalStrippedStr = None
    credit_terms_days: int = Field(default=30, ge=0)


class CustomerUpdateDto(BaseModel):
    """Request DTO for updating customer fields.

    Unknown fields are rejected with a 422 rather than silently ignored.
    """

    model_config = ConfigDict(extra="forbid")

    name: OptionalNonEmptyStr = None
    tin: OptionalStrippedStr = None
    address: OptionalStrippedStr = None
    contact_number: OptionalStrippedStr = None
    email: OptionalStrippedStr = None
    credit_terms_days: int | None = Field(default=None, ge=0)
    status: CustomerStatusEnum | None = None


class CustomerResponseDto(BaseModel):
    """Response DTO for a customer."""

    id: str
    code: str
    name: str
    tin: str | None
    address: str | None
    contact_number: str | None
    email: str | None
    credit_terms_days: int
    status: CustomerStatusEnum
    created_at: datetime
    updated_at: datetime


class CustomerListResponseDto(BaseModel):
    """Response DTO for a list of customers."""

    customers: list[CustomerResponseDto]
    count: int
