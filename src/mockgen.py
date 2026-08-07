"""Deterministic demo-data generation for the AR module.

Adapted from the TiezAccountingWebApp ``src/mockgen.py`` conventions:
``configure_fake_seed`` seeds faker and stdlib random so the demo data is
reproducible across worktrees.
"""

from datetime import date, datetime, timedelta
import random

from faker import Faker
from sqlmodel import Session

from src.dataenum import InvoiceStatusEnum
from src.generators import (
    generate_credit_memo_number,
    generate_invoice_number,
    generate_receipt_number,
)
from src.models import CreditMemo, Customer, Invoice, InvoiceLine, Receipt, ReceiptAllocation

fake = Faker()


def configure_fake_seed(seed: int | None) -> None:
    """Seed faker and stdlib random for deterministic mock generation."""
    if seed is None:
        return
    random.seed(seed)
    fake.seed_instance(seed)


def _make_customer(index: int) -> Customer:
    """Build one fake customer with a stable code."""
    return Customer(
        code=f"CUS-{index:04d}",
        name=fake.company(),
        tin=f"{fake.random_number(digits=3, fix_len=True)}-{fake.random_number(digits=3, fix_len=True)}-{fake.random_number(digits=3, fix_len=True)}",
        address=fake.street_address(),
        contact_number=fake.phone_number()[:20],
        email=fake.company_email(),
        credit_terms_days=random.choice([7, 15, 30]),
    )


def _make_invoice(customer: Customer, created_at: datetime, status: InvoiceStatusEnum) -> Invoice:
    """Build one fake invoice with 1-3 lines; balance mirrors status."""
    line_count = random.randint(1, 3)
    lines = []
    total = 0.0
    for _ in range(line_count):
        unit_price = round(random.uniform(100.0, 2500.0), 2)
        quantity = random.randint(1, 5)
        amount = round(quantity * unit_price, 2)
        total += amount
        lines.append(
            InvoiceLine(
                description=fake.catch_phrase()[:60],
                quantity=quantity,
                unit_price=unit_price,
                amount=amount,
                gl_account_code="4100",
            )
        )

    due_date = created_at + timedelta(days=customer.credit_terms_days)
    balance = 0.0
    if status in (InvoiceStatusEnum.issued, InvoiceStatusEnum.partially_paid):
        if status == InvoiceStatusEnum.partially_paid:
            balance = round(total * random.uniform(0.3, 0.9), 2)
        else:
            balance = total

    invoice = Invoice(
        customer_id=customer.id,
        invoice_date=created_at,
        due_date=due_date,
        status=status,
        total_amount=round(total, 2),
        balance=balance,
        lines=lines,
    )
    return invoice


def seed_demo_data(
    session: Session,
    *,
    customer_count: int = 8,
    months_back: int = 4,
    seed: int | None = 42,
) -> dict[str, int]:
    """Seed customers, invoices, receipts, and credit memos into the session.

    Returns a summary of created counts.
    """
    configure_fake_seed(seed)
    today = date.today()
    counts = {"customers": 0, "invoices": 0, "receipts": 0, "credit_memos": 0}

    for index in range(1, customer_count + 1):
        customer = _make_customer(index)
        session.add(customer)
        session.flush()
        counts["customers"] += 1

        outstanding: list[Invoice] = []
        for _ in range(random.randint(2, 4)):
            created_at = datetime.combine(
                today - timedelta(days=random.randint(5, 30 * months_back)),
                datetime.min.time(),
            )
            roll = random.random()
            if roll < 0.35:
                status = InvoiceStatusEnum.paid
            elif roll < 0.55:
                status = InvoiceStatusEnum.partially_paid
            else:
                status = InvoiceStatusEnum.issued
            invoice = _make_invoice(customer, created_at, status)
            invoice.invoice_number = generate_invoice_number(session, created_at)
            if status != InvoiceStatusEnum.paid:
                invoice.gl_post_stub = f"DR 1200 AR {invoice.total_amount:.2f} | CR 4100 Income {invoice.total_amount:.2f}"
            session.add(invoice)
            session.flush()
            counts["invoices"] += 1

            if status in (InvoiceStatusEnum.paid, InvoiceStatusEnum.partially_paid):
                paid = invoice.total_amount if status == InvoiceStatusEnum.paid else invoice.balance
                receipt = Receipt(
                    receipt_number=generate_receipt_number(session, created_at),
                    customer=customer,
                    payment_date=created_at + timedelta(days=2),
                    amount=paid,
                    gl_post_stub=f"DR 1100 Cash {paid:.2f} | CR 1200 AR {paid:.2f}",
                    allocations=[ReceiptAllocation(invoice=invoice, amount=paid)],
                )
                session.add(receipt)
                counts["receipts"] += 1
            else:
                outstanding.append(invoice)

        if outstanding and random.random() < 0.3:
            session.add(
                CreditMemo(
                    credit_memo_number=generate_credit_memo_number(
                        session, datetime.combine(today, datetime.min.time())
                    ),
                    customer=customer,
                    credit_date=datetime.combine(today - timedelta(days=3), datetime.min.time()),
                    amount=round(min(outstanding[0].balance, random.uniform(50.0, 200.0)), 2),
                    reason="Demo credit adjustment",
                )
            )
            counts["credit_memos"] += 1

    session.commit()
    return counts
