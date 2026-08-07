"""Smoke tests for the fpdf2 renderers (bill, credit memo, aging PDF)."""

from datetime import datetime

from src.dataenum import CreditMemoStatusEnum, InvoiceStatusEnum
from src.models import CreditMemo, Customer, Invoice, InvoiceLine
from src.reports.aging import compute_aging
from src.reports.aging_pdf import render_aging_pdf
from src.reports.bill import render_bill_pdf
from src.reports.credit_memo import render_credit_memo_pdf
from tests.helpers.pdf_asserts import pdf_contains


def _customer() -> Customer:
    return Customer(code="CUS-0001", name="Acme Corp", tin="123-456-789")


def test_bill_pdf_contains_document_metadata() -> None:
    customer = _customer()
    invoice = Invoice(
        invoice_number="SI-2026-08-001",
        customer=customer,
        invoice_date=datetime(2026, 8, 1),
        due_date=datetime(2026, 8, 31),
        status=InvoiceStatusEnum.issued,
        total_amount=1250.0,
        balance=1250.0,
        lines=[
            InvoiceLine(description="Consulting", quantity=2, unit_price=500.0, amount=1000.0),
            InvoiceLine(description="Travel", quantity=1, unit_price=250.0, amount=250.0),
        ],
    )

    content = render_bill_pdf(invoice)

    assert content.startswith(b"%PDF")
    assert pdf_contains(content, "SI-2026-08-001")
    assert pdf_contains(content, "Acme Corp")
    assert pdf_contains(content, "PHP 1,250.00")


def test_credit_memo_pdf_contains_document_metadata() -> None:
    customer = _customer()
    memo = CreditMemo(
        credit_memo_number="CM-2026-08-001",
        customer=customer,
        credit_date=datetime(2026, 8, 6),
        amount=200.0,
        reason="Price adjustment",
        status=CreditMemoStatusEnum.issued,
    )

    content = render_credit_memo_pdf(memo)

    assert content.startswith(b"%PDF")
    assert pdf_contains(content, "CM-2026-08-001")
    assert pdf_contains(content, "Acme Corp")
    assert pdf_contains(content, "PHP 200.00")


def test_aging_pdf_contains_customer_summary(db_session) -> None:
    customer = _customer()
    db_session.add(customer)
    db_session.commit()
    db_session.add(
        Invoice(
            invoice_number="SI-2026-08-001",
            customer=customer,
            invoice_date=datetime(2026, 7, 1),
            due_date=datetime(2026, 7, 31),
            status="issued",
            total_amount=500.0,
            balance=500.0,
        )
    )
    db_session.commit()

    report = compute_aging(db_session)
    content = render_aging_pdf(report)

    assert content.startswith(b"%PDF")
    assert pdf_contains(content, "CUS-0001")
    assert pdf_contains(content, "Acme Corp")
