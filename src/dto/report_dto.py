"""Report DTOs for the AR module."""

from datetime import date, datetime

from pydantic import BaseModel

from src.reports.aging import BUCKETS


class AgingRowDto(BaseModel):
    """One outstanding invoice row in the aging report."""

    customer_id: str
    customer_code: str
    customer_name: str
    invoice_id: str
    invoice_number: str
    invoice_date: datetime
    due_date: datetime
    days_overdue: int
    bucket: str
    balance: float


class AgingCustomerSummaryDto(BaseModel):
    """Per-customer bucket totals."""

    customer_id: str
    code: str
    name: str
    buckets: dict[str, float]
    total: float


class AgingReportDto(BaseModel):
    """Full aging report payload."""

    as_of: date
    bucket_labels: dict[str, str] = {key: value[0] for key, value in BUCKETS.items()}
    rows: list[AgingRowDto]
    customer_summaries: list[AgingCustomerSummaryDto]
    totals: dict[str, float]
