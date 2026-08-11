"""Unit tests for the aging report computation."""

from datetime import date, datetime, timedelta

from src.models import Customer, Invoice
from src.reports.aging import (
    BUCKETS,
    bucket_for_days,
    compute_aging,
)


def _customer(db_session, code: str, name: str) -> Customer:
    customer = Customer(code=code, name=name)
    db_session.add(customer)
    db_session.commit()
    return customer


def _invoice(
    db_session,
    customer: Customer,
    invoice_number: str,
    due_date: datetime,
    amount: float,
    status: str,
) -> Invoice:
    invoice = Invoice(
        invoice_number=invoice_number,
        customer=customer,
        invoice_date=due_date - timedelta(days=30),
        due_date=due_date,
        total_amount=amount,
        balance=amount if status in ("issued", "partially_paid") else 0.0,
        status=status,
    )
    db_session.add(invoice)
    db_session.commit()
    return invoice


def test_bucket_for_days_boundaries() -> None:
    assert bucket_for_days(0) == "0_30"
    assert bucket_for_days(30) == "0_30"
    assert bucket_for_days(31) == "31_60"
    assert bucket_for_days(60) == "31_60"
    assert bucket_for_days(61) == "61_90"
    assert bucket_for_days(90) == "61_90"
    assert bucket_for_days(91) == "over_90"
    assert bucket_for_days(500) == "over_90"


def test_compute_aging_buckets_and_totals(db_session) -> None:
    customer = _customer(db_session, "CUS-0001", "Acme Corp")
    as_of = date(2026, 8, 31)
    _invoice(
        db_session,
        customer,
        "SI-2026-08-001",
        datetime(2026, 8, 31),  # current
        100.0,
        "issued",
    )
    _invoice(
        db_session,
        customer,
        "SI-2026-07-001",
        datetime(2026, 7, 31),  # 31 days overdue -> 31_60
        200.0,
        "issued",
    )
    _invoice(
        db_session,
        customer,
        "SI-2026-06-001",
        datetime(2026, 5, 31),  # 92 days overdue -> over_90
        300.0,
        "partially_paid",
    )
    _invoice(
        db_session,
        customer,
        "SI-2026-08-002",
        datetime(2026, 8, 1),
        400.0,
        "paid",  # excluded
    )
    _invoice(
        db_session,
        customer,
        "SI-2026-08-003",
        datetime(2026, 8, 1),
        500.0,
        "void",  # excluded
    )

    report = compute_aging(db_session, as_of)

    assert len(report.rows) == 3
    assert report.totals == {"0_30": 100.0, "31_60": 200.0, "61_90": 0.0, "over_90": 300.0}
    assert len(report.customer_summaries) == 1
    summary = report.customer_summaries[0]
    assert summary.code == "CUS-0001"
    assert summary.total == 600.0
    assert summary.buckets["0_30"] == 100.0


def test_compute_aging_groups_by_customer(db_session) -> None:
    acme = _customer(db_session, "CUS-0001", "Acme Corp")
    beta = _customer(db_session, "CUS-0002", "Beta Inc")
    as_of = date(2026, 8, 31)
    _invoice(db_session, acme, "SI-2026-08-001", datetime(2026, 8, 31), 100.0, "issued")
    _invoice(db_session, beta, "SI-2026-07-001", datetime(2026, 7, 31), 250.0, "issued")

    report = compute_aging(db_session, as_of)

    assert len(report.customer_summaries) == 2
    by_code = {summary.code: summary for summary in report.customer_summaries}
    assert by_code["CUS-0001"].buckets["0_30"] == 100.0
    assert by_code["CUS-0002"].buckets["31_60"] == 250.0
    assert report.totals["0_30"] == 100.0
    assert report.totals["31_60"] == 250.0


def test_compute_aging_empty(db_session) -> None:
    report = compute_aging(db_session, date(2026, 8, 31))
    assert report.rows == []
    assert report.customer_summaries == []
    assert report.totals == dict.fromkeys(BUCKETS, 0.0)


def test_compute_aging_clamps_negative_days_to_current(db_session) -> None:
    customer = _customer(db_session, "CUS-0001", "Acme Corp")
    _invoice(
        db_session,
        customer,
        "SI-2026-09-001",
        datetime(2026, 9, 30),  # not yet due
        150.0,
        "issued",
    )
    report = compute_aging(db_session, date(2026, 8, 31))
    assert report.rows[0].days_overdue == 0
    assert report.rows[0].bucket == "0_30"
