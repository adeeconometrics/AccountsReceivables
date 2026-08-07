"""Receipt (collection) DTOs for the AR module."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from src.dto.validators import (
    NonNegativeAmount,
    OptionalStrippedStr,
    PositiveAmount,
    RequiredNonEmptyStr,
)


class ReceiptAllocationDto(BaseModel):
    """Request DTO for allocating part of a receipt to an invoice."""

    invoice_id: RequiredNonEmptyStr
    amount: PositiveAmount


class ReceiptCreateDto(BaseModel):
    """Request DTO for recording a payment received from a customer."""

    customer_id: RequiredNonEmptyStr
    payment_date: datetime
    amount: PositiveAmount
    allocations: list[ReceiptAllocationDto] = Field(default_factory=list)
    remarks: OptionalStrippedStr = None


class ReceiptUpdateDto(BaseModel):
    """Request DTO for updating receipt fields.

    Allocations are managed through a dedicated endpoint in phase 2.
    """

    model_config = ConfigDict(extra="forbid")

    remarks: OptionalStrippedStr = None


class ReceiptAllocationResponseDto(BaseModel):
    """Response DTO for a receipt allocation."""

    id: str
    invoice_id: str
    amount: float


class ReceiptResponseDto(BaseModel):
    """Response DTO for a receipt."""

    id: str
    receipt_number: str
    customer_id: str
    payment_date: datetime
    amount: float
    unallocated_amount: NonNegativeAmount
    remarks: str | None
    gl_post_stub: str | None
    allocations: list[ReceiptAllocationResponseDto]
    created_at: datetime
    updated_at: datetime


class ReceiptListResponseDto(BaseModel):
    """Response DTO for a list of receipts."""

    receipts: list[ReceiptResponseDto]
    count: int
