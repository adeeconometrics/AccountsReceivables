"""Credit memo DTOs for the AR module."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from src.dataenum import CreditMemoStatusEnum
from src.dto.validators import (
    OptionalNonEmptyDescriptionStr,
    OptionalStrippedStr,
    PositiveAmount,
    RequiredNonEmptyStr,
)


class CreditMemoCreateDto(BaseModel):
    """Request DTO for creating a credit memo.

    ``invoice_id`` is optional: a memo may stand alone (customer-level credit)
    or be applied against a specific invoice.
    """

    customer_id: RequiredNonEmptyStr
    invoice_id: OptionalStrippedStr = None
    credit_date: datetime
    amount: PositiveAmount
    reason: OptionalNonEmptyDescriptionStr = None


class CreditMemoUpdateDto(BaseModel):
    """Request DTO for updating credit memo fields."""

    model_config = ConfigDict(extra="forbid")

    reason: OptionalNonEmptyDescriptionStr = None
    status: CreditMemoStatusEnum | None = None


class CreditMemoResponseDto(BaseModel):
    """Response DTO for a credit memo."""

    id: str
    credit_memo_number: str
    customer_id: str
    invoice_id: str | None
    credit_date: datetime
    amount: float
    reason: str | None
    status: CreditMemoStatusEnum
    gl_post_stub: str | None
    created_at: datetime
    updated_at: datetime


class CreditMemoListResponseDto(BaseModel):
    """Response DTO for a list of credit memos."""

    credit_memos: list[CreditMemoResponseDto]
    count: int
