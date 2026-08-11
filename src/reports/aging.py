"""Aging report computation for the AR module."""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional

from sqlmodel import Session, select

from src.dataenum import InvoiceStatusEnum
from src.models import Customer, Invoice

BALANCE_EPSILON = 0.005

# bucket key -> (label, min overdue days, max overdue days)
BUCKETS: dict[str, tuple[str, int, Optional[int]]] = {
    "0_30": ("0-30 days", 0, 30),
    "31_60": ("31-60 days", 31, 60),
    "61_90": ("61-90 days", 61, 90),
    "over_90": ("Over 90 days", 91, None),
}


@dataclass
class AgingRow:
    """One outstanding invoice with its aging bucket."""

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


@dataclass
class AgingCustomerSummary:
    """Per-customer bucket totals."""

    customer_id: str
    code: str
    name: str
    buckets: dict[str, float] = field(default_factory=dict)
    total: float = 0.0


@dataclass
class AgingReport:
    """Full aging report: rows, per-customer summaries, and grand totals."""

    as_of: date
    rows: list[AgingRow] = field(default_factory=list)
    customer_summaries: list[AgingCustomerSummary] = field(default_factory=list)
    totals: dict[str, float] = field(default_factory=dict)


def bucket_for_days(days_overdue: int) -> str:
    """Return the bucket key for a number of overdue days."""
    for key, (_label, min_days, max_days) in BUCKETS.items():
        if days_overdue >= min_days and (max_days is None or days_overdue <= max_days):
            return key
    return "over_90"


def compute_aging(session: Session, as_of: Optional[date] = None) -> AgingReport:
    """Compute the AR aging report as of a given date.

    Only issued/partially-paid invoices with a positive balance are included;
    ``overdue`` is derived from ``due_date`` vs ``as_of`` (never persisted).
    """
    effective_as_of = as_of or date.today()
    report = AgingReport(as_of=effective_as_of)
    report.totals = dict.fromkeys(BUCKETS, 0.0)

    invoices = session.exec(
        select(Invoice)
        .where(
            Invoice.status.in_([InvoiceStatusEnum.issued, InvoiceStatusEnum.partially_paid]),
            Invoice.balance > BALANCE_EPSILON,
        )
        .order_by(Invoice.due_date.asc())
    ).all()

    customer_cache: dict[str, Customer] = {}
    summaries: dict[str, AgingCustomerSummary] = {}

    for invoice in invoices:
        customer = customer_cache.get(invoice.customer_id)
        if customer is None:
            customer = session.get(Customer, invoice.customer_id)
            if customer is None:
                continue
            customer_cache[invoice.customer_id] = customer

        days_overdue = max(0, (effective_as_of - invoice.due_date.date()).days)
        bucket = bucket_for_days(days_overdue)

        report.rows.append(
            AgingRow(
                customer_id=customer.id,
                customer_code=customer.code,
                customer_name=customer.name,
                invoice_id=invoice.id,
                invoice_number=invoice.invoice_number,
                invoice_date=invoice.invoice_date,
                due_date=invoice.due_date,
                days_overdue=days_overdue,
                bucket=bucket,
                balance=invoice.balance,
            )
        )
        report.totals[bucket] = round(report.totals[bucket] + invoice.balance, 2)

        summary = summaries.get(customer.id)
        if summary is None:
            summary = AgingCustomerSummary(
                customer_id=customer.id,
                code=customer.code,
                name=customer.name,
                buckets=dict.fromkeys(BUCKETS, 0.0),
            )
            summaries[customer.id] = summary
        summary.buckets[bucket] = round(summary.buckets[bucket] + invoice.balance, 2)
        summary.total = round(summary.total + invoice.balance, 2)

    report.customer_summaries = sorted(summaries.values(), key=lambda summary: summary.code)
    return report
