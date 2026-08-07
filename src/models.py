"""SQLModel ORM models for the AR module.

Follows the TiezAccountingWebApp conventions: UUID string PKs, snake_case
table names, ``created_at``/``updated_at`` on a shared ``BaseModel``, money
as ``float``.
"""

from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy.orm import Mapped
from sqlmodel import Field, Relationship, SQLModel

from src.dataenum import (
    ActionTypeEnum,
    CreditMemoStatusEnum,
    CustomerStatusEnum,
    InvoiceStatusEnum,
)
import src.patches  # noqa: F401


class BaseModel(SQLModel):
    """Base model with common audit fields."""

    created_at: Mapped[datetime] = Field(default_factory=datetime.now)
    updated_at: Mapped[datetime] = Field(default_factory=datetime.now)


class Customer(BaseModel, table=True):
    """A customer the company bills for goods or services."""

    __tablename__ = "customers"

    id: Mapped[str] = Field(default_factory=lambda: str(uuid4()), max_length=36, primary_key=True)
    code: Mapped[str] = Field(index=True, unique=True)
    name: Mapped[str] = Field(index=True)
    tin: Mapped[Optional[str]] = Field(default=None)
    address: Mapped[Optional[str]] = Field(default=None)
    contact_number: Mapped[Optional[str]] = Field(default=None)
    email: Mapped[Optional[str]] = Field(default=None)
    credit_terms_days: Mapped[int] = Field(default=30)
    status: Mapped[CustomerStatusEnum] = Field(default=CustomerStatusEnum.active, index=True)

    invoices: Mapped[list["Invoice"]] = Relationship(
        back_populates="customer",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
    receipts: Mapped[list["Receipt"]] = Relationship(back_populates="customer")
    credit_memos: Mapped[list["CreditMemo"]] = Relationship(back_populates="customer")


class Invoice(BaseModel, table=True):
    """A sales invoice (bill) issued to a customer."""

    __tablename__ = "invoices"

    id: Mapped[str] = Field(default_factory=lambda: str(uuid4()), max_length=36, primary_key=True)
    invoice_number: Mapped[str] = Field(index=True, unique=True)
    customer_id: Mapped[str] = Field(foreign_key="customers.id", index=True)
    invoice_date: Mapped[datetime]
    due_date: Mapped[datetime]
    status: Mapped[InvoiceStatusEnum] = Field(default=InvoiceStatusEnum.draft, index=True)
    total_amount: Mapped[float] = Field(default=0.0)
    balance: Mapped[float] = Field(default=0.0)
    remarks: Mapped[Optional[str]] = Field(default=None)
    # GL posting is stubbed for the MVP: documents the expected DR/CR lines.
    gl_post_stub: Mapped[Optional[str]] = Field(default=None)

    customer: Mapped[Customer] = Relationship(back_populates="invoices")
    lines: Mapped[list["InvoiceLine"]] = Relationship(
        back_populates="invoice",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
    credit_memos: Mapped[list["CreditMemo"]] = Relationship(back_populates="invoice")
    allocations: Mapped[list["ReceiptAllocation"]] = Relationship(back_populates="invoice")


class InvoiceLine(BaseModel, table=True):
    """A single line item on a sales invoice."""

    __tablename__ = "invoice_lines"

    id: Mapped[str] = Field(default_factory=lambda: str(uuid4()), max_length=36, primary_key=True)
    invoice_id: Mapped[str] = Field(foreign_key="invoices.id", index=True)
    description: Mapped[str]
    quantity: Mapped[float] = Field(default=1.0)
    unit_price: Mapped[float] = Field(default=0.0)
    amount: Mapped[float] = Field(default=0.0)
    # Chart of Accounts code for the income account (free text for the MVP).
    gl_account_code: Mapped[Optional[str]] = Field(default=None)

    invoice: Mapped[Invoice] = Relationship(back_populates="lines")


class Receipt(BaseModel, table=True):
    """A payment collected from a customer."""

    __tablename__ = "receipts"

    id: Mapped[str] = Field(default_factory=lambda: str(uuid4()), max_length=36, primary_key=True)
    receipt_number: Mapped[str] = Field(index=True, unique=True)
    customer_id: Mapped[str] = Field(foreign_key="customers.id", index=True)
    payment_date: Mapped[datetime]
    amount: Mapped[float] = Field(default=0.0)
    remarks: Mapped[Optional[str]] = Field(default=None)
    # GL posting is stubbed for the MVP: documents the expected DR/CR lines.
    gl_post_stub: Mapped[Optional[str]] = Field(default=None)

    customer: Mapped[Customer] = Relationship(back_populates="receipts")
    allocations: Mapped[list["ReceiptAllocation"]] = Relationship(
        back_populates="receipt",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )


class ReceiptAllocation(BaseModel, table=True):
    """Allocation of a receipt amount against a specific invoice."""

    __tablename__ = "receipt_allocations"

    id: Mapped[str] = Field(default_factory=lambda: str(uuid4()), max_length=36, primary_key=True)
    receipt_id: Mapped[str] = Field(foreign_key="receipts.id", index=True)
    invoice_id: Mapped[str] = Field(foreign_key="invoices.id", index=True)
    amount: Mapped[float] = Field(default=0.0)

    receipt: Mapped[Receipt] = Relationship(back_populates="allocations")
    invoice: Mapped[Invoice] = Relationship(back_populates="allocations")


class CreditMemo(BaseModel, table=True):
    """A credit memo that reduces a customer's outstanding balance."""

    __tablename__ = "credit_memos"

    id: Mapped[str] = Field(default_factory=lambda: str(uuid4()), max_length=36, primary_key=True)
    credit_memo_number: Mapped[str] = Field(index=True, unique=True)
    customer_id: Mapped[str] = Field(foreign_key="customers.id", index=True)
    invoice_id: Mapped[Optional[str]] = Field(default=None, foreign_key="invoices.id", index=True)
    credit_date: Mapped[datetime]
    amount: Mapped[float] = Field(default=0.0)
    reason: Mapped[Optional[str]] = Field(default=None)
    status: Mapped[CreditMemoStatusEnum] = Field(default=CreditMemoStatusEnum.draft, index=True)
    # GL posting is stubbed for the MVP: documents the expected DR/CR lines.
    gl_post_stub: Mapped[Optional[str]] = Field(default=None)

    customer: Mapped[Customer] = Relationship(back_populates="credit_memos")
    invoice: Mapped[Optional[Invoice]] = Relationship(back_populates="credit_memos")


class AuditEntry(BaseModel, table=True):
    """Lightweight audit trail for AR document actions.

    Written via ``src.audit.record_audit``; read-only access for the MVP.
    """

    __tablename__ = "ar_audits"

    id: Mapped[str] = Field(default_factory=lambda: str(uuid4()), max_length=36, primary_key=True)
    action: Mapped[ActionTypeEnum] = Field(index=True)
    entity_type: Mapped[str] = Field(index=True)
    entity_id: Mapped[str] = Field(index=True)
    detail: Mapped[Optional[str]] = Field(default=None)
