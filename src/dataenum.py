"""Domain enums for the AR module.

Adapted from the TiezAccountingWebApp ``src/dataenum.py`` conventions:
``StrEnum`` with snake_case values.
"""

from enum import StrEnum


class CustomerStatusEnum(StrEnum):
    """Lifecycle status of a customer."""

    active = "active"
    closed = "closed"


class InvoiceStatusEnum(StrEnum):
    """Lifecycle status of a sales invoice (bill).

    ``overdue`` is intentionally NOT a member: it is a derived state computed
    at query time from ``due_date`` and the unpaid balance.
    """

    draft = "draft"
    issued = "issued"
    partially_paid = "partially_paid"
    paid = "paid"
    void = "void"


class CreditMemoStatusEnum(StrEnum):
    """Lifecycle status of a credit memo."""

    draft = "draft"
    issued = "issued"
    void = "void"


class DocumentTypeEnum(StrEnum):
    """Supported document domains for the monthly-sequence number generators."""

    sales_invoice = "sales_invoice"
    receipt = "receipt"
    credit_memo = "credit_memo"


class ActionTypeEnum(StrEnum):
    """Actions tracked in the AR audit trail (phase 2+)."""

    create = "create"
    update = "update"
    issued = "issued"
    voided = "voided"
    payment_applied = "payment_applied"
