"""Baseline tests for the SQLModel ORM models."""

from datetime import datetime

import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import SQLModel, select

from src.dataenum import (
    CreditMemoStatusEnum,
    CustomerStatusEnum,
    InvoiceStatusEnum,
)
from src.models import (
    CreditMemo,
    Customer,
    Invoice,
    InvoiceLine,
    Receipt,
    ReceiptAllocation,
)


def _customer() -> Customer:
    return Customer(code="CUS-0001", name="Acme Corp")


def _invoice(customer: Customer, invoice_number: str = "SI-202608-001") -> Invoice:
    return Invoice(
        invoice_number=invoice_number,
        customer=customer,
        invoice_date=datetime(2026, 8, 1),
        due_date=datetime(2026, 8, 31),
        total_amount=1000.0,
        balance=1000.0,
        lines=[
            InvoiceLine(
                description="Consulting",
                quantity=2,
                unit_price=500.0,
                amount=1000.0,
                gl_account_code="4100",
            )
        ],
    )


def test_all_ar_tables_are_registered() -> None:
    table_names = set(SQLModel.metadata.tables)
    assert {
        "customers",
        "invoices",
        "invoice_lines",
        "receipts",
        "receipt_allocations",
        "credit_memos",
    } <= table_names


def test_customer_has_defaults() -> None:
    customer = _customer()
    assert customer.status == CustomerStatusEnum.active
    assert customer.credit_terms_days == 30
    assert customer.tin is None
    assert len(customer.id) == 36
    assert customer.created_at is not None
    assert customer.updated_at is not None


def test_invoice_has_defaults() -> None:
    invoice = Invoice(
        invoice_number="SI-202608-001",
        customer=_customer(),
        invoice_date=datetime(2026, 8, 1),
        due_date=datetime(2026, 8, 31),
    )
    assert invoice.status == InvoiceStatusEnum.draft
    assert invoice.total_amount == 0.0
    assert invoice.balance == 0.0
    assert invoice.gl_post_stub is None


def test_customer_code_is_unique(db_session) -> None:
    db_session.add(_customer())
    db_session.commit()
    db_session.add(_customer())
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_invoice_number_is_unique(db_session) -> None:
    customer = _customer()
    db_session.add(customer)
    db_session.commit()
    db_session.add(_invoice(customer))
    db_session.commit()
    db_session.add(_invoice(customer))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_invoice_and_lines_persist_with_customer(db_session) -> None:
    customer = _customer()
    invoice = _invoice(customer)
    customer.invoices.append(invoice)
    db_session.add(customer)
    db_session.commit()

    loaded = db_session.exec(select(Invoice)).first()
    assert loaded is not None
    assert loaded.invoice_number == "SI-202608-001"
    assert len(loaded.lines) == 1
    assert loaded.lines[0].amount == 1000.0
    assert loaded.customer.name == "Acme Corp"


def test_invoice_line_cascade_on_invoice_delete(db_session) -> None:
    customer = _customer()
    invoice = _invoice(customer)
    db_session.add(customer)
    db_session.commit()

    db_session.delete(invoice)
    db_session.commit()

    assert db_session.exec(select(InvoiceLine)).first() is None


def test_customer_cascade_deletes_invoices(db_session) -> None:
    customer = _customer()
    _invoice(customer)
    db_session.add(customer)
    db_session.commit()

    db_session.delete(customer)
    db_session.commit()

    assert db_session.exec(select(Invoice)).first() is None
    assert db_session.exec(select(InvoiceLine)).first() is None


def test_receipt_and_allocations_persist(db_session) -> None:
    customer = _customer()
    invoice = _invoice(customer)
    receipt = Receipt(
        receipt_number="RC-202608-001",
        customer=customer,
        payment_date=datetime(2026, 8, 5),
        amount=500.0,
        allocations=[ReceiptAllocation(invoice=invoice, amount=500.0)],
    )
    db_session.add(receipt)
    db_session.commit()

    loaded = db_session.exec(select(Receipt)).first()
    assert loaded is not None
    assert len(loaded.allocations) == 1
    assert loaded.allocations[0].amount == 500.0
    assert loaded.allocations[0].invoice.invoice_number == "SI-202608-001"


def test_credit_memo_persists_with_optional_invoice(db_session) -> None:
    customer = _customer()
    invoice = _invoice(customer)
    memo = CreditMemo(
        credit_memo_number="CM-202608-001",
        customer=customer,
        invoice=invoice,
        credit_date=datetime(2026, 8, 6),
        amount=200.0,
        reason="Price adjustment",
    )
    db_session.add(memo)
    db_session.commit()

    loaded = db_session.exec(select(CreditMemo)).first()
    assert loaded is not None
    assert loaded.status == CreditMemoStatusEnum.draft
    assert loaded.invoice.invoice_number == "SI-202608-001"
