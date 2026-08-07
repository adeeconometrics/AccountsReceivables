"""Tests for the monthly-sequence document number generators."""

from datetime import datetime

from src.generators import (
    generate_credit_memo_number,
    generate_invoice_number,
    generate_receipt_number,
)
from src.models import CreditMemo, Customer, Invoice, Receipt


def _seed_customer(db_session) -> Customer:
    customer = Customer(code="CUS-0001", name="Acme Corp")
    db_session.add(customer)
    db_session.commit()
    return customer


def test_invoice_number_starts_at_001(db_session) -> None:
    assert generate_invoice_number(db_session, datetime(2026, 8, 1)) == "SI-2026-08-001"


def test_invoice_number_sequences_within_month(db_session) -> None:
    customer = _seed_customer(db_session)
    db_session.add(
        Invoice(
            invoice_number=generate_invoice_number(db_session, datetime(2026, 8, 1)),
            customer=customer,
            invoice_date=datetime(2026, 8, 1),
            due_date=datetime(2026, 8, 31),
        )
    )
    db_session.commit()
    assert generate_invoice_number(db_session, datetime(2026, 8, 15)) == "SI-2026-08-002"


def test_invoice_number_resets_by_month(db_session) -> None:
    customer = _seed_customer(db_session)
    db_session.add(
        Invoice(
            invoice_number=generate_invoice_number(db_session, datetime(2026, 8, 1)),
            customer=customer,
            invoice_date=datetime(2026, 8, 1),
            due_date=datetime(2026, 8, 31),
        )
    )
    db_session.commit()
    assert generate_invoice_number(db_session, datetime(2026, 9, 1)) == "SI-2026-09-001"


def test_invoice_number_ignores_foreign_formats(db_session) -> None:
    customer = _seed_customer(db_session)
    db_session.add(
        Invoice(
            invoice_number="SI-2026-08-001",
            customer=customer,
            invoice_date=datetime(2026, 8, 1),
            due_date=datetime(2026, 8, 31),
        )
    )
    db_session.add(
        Invoice(
            invoice_number="SI-2026-08-extra",
            customer=customer,
            invoice_date=datetime(2026, 8, 2),
            due_date=datetime(2026, 8, 31),
        )
    )
    db_session.commit()
    assert generate_invoice_number(db_session, datetime(2026, 8, 3)) == "SI-2026-08-002"


def test_receipt_number_sequences_independently(db_session) -> None:
    customer = _seed_customer(db_session)
    db_session.add(
        Receipt(
            receipt_number=generate_receipt_number(db_session, datetime(2026, 8, 5)),
            customer=customer,
            payment_date=datetime(2026, 8, 5),
            amount=100.0,
        )
    )
    db_session.commit()
    assert generate_receipt_number(db_session, datetime(2026, 8, 6)) == "RC-2026-08-002"


def test_credit_memo_number_uses_own_sequence(db_session) -> None:
    customer = _seed_customer(db_session)
    db_session.add(
        CreditMemo(
            credit_memo_number=generate_credit_memo_number(db_session, datetime(2026, 8, 6)),
            customer=customer,
            credit_date=datetime(2026, 8, 6),
            amount=50.0,
        )
    )
    db_session.commit()
    assert generate_credit_memo_number(db_session, datetime(2026, 8, 7)) == "CM-2026-08-002"
