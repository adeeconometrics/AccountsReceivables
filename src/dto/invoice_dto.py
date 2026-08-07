"""Invoice (bill) DTOs for the AR module."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from src.dataenum import InvoiceStatusEnum
from src.dto.validators import (
    NonNegativeAmount,
    OptionalNonEmptyDescriptionStr,
    OptionalStrippedStr,
    RequiredDescriptionStr,
    RequiredNonEmptyStr,
)


class InvoiceLineCreateDto(BaseModel):
    """Request DTO for a single invoice line."""

    description: RequiredDescriptionStr
    quantity: float = Field(default=1.0, gt=0)
    unit_price: NonNegativeAmount
    amount: NonNegativeAmount
    gl_account_code: OptionalStrippedStr = None


class InvoiceLineUpdateDto(BaseModel):
    """Request DTO for updating a single invoice line (draft state only)."""

    model_config = ConfigDict(extra="forbid")

    description: OptionalNonEmptyDescriptionStr = None
    quantity: float | None = Field(default=None, gt=0)
    unit_price: Optional[float] = Field(default=None, ge=0)
    amount: Optional[float] = Field(default=None, ge=0)
    gl_account_code: OptionalStrippedStr = None


class InvoiceCreateDto(BaseModel):
    """Request DTO for creating a sales invoice."""

    customer_id: RequiredNonEmptyStr
    invoice_date: datetime
    due_date: datetime
    lines: list[InvoiceLineCreateDto] = Field(min_length=1)
    remarks: OptionalStrippedStr = None


class InvoiceUpdateDto(BaseModel):
    """Request DTO for updating invoice fields.

    Line-level edits are intentionally not allowed here; they belong to a
    dedicated draft-lines endpoint in phase 2.
    """

    model_config = ConfigDict(extra="forbid")

    remarks: OptionalStrippedStr = None
    status: InvoiceStatusEnum | None = None


class InvoiceLineResponseDto(BaseModel):
    """Response DTO for an invoice line."""

    id: str
    description: str
    quantity: float
    unit_price: float
    amount: float
    gl_account_code: str | None


class InvoiceResponseDto(BaseModel):
    """Response DTO for a sales invoice."""

    id: str
    invoice_number: str
    customer_id: str
    invoice_date: datetime
    due_date: datetime
    status: InvoiceStatusEnum
    total_amount: float
    balance: float
    remarks: str | None
    gl_post_stub: str | None
    lines: list[InvoiceLineResponseDto]
    created_at: datetime
    updated_at: datetime


class InvoiceListResponseDto(BaseModel):
    """Response DTO for a list of invoices."""

    invoices: list[InvoiceResponseDto]
    count: int
