"""Monthly-sequence document number generators for the AR module.

Adapted from the TiezAccountingWebApp ``src/generators.py`` pattern:
document numbers reset each month and are padded to a fixed width.

Format: ``<KIND>-<YYYY>-<MM>-<NNN>`` (e.g. ``SI-2026-08-001``).
"""

from collections.abc import Sequence
from datetime import datetime
import re

from sqlalchemy import func
from sqlmodel import Session, SQLModel, select

SEQUENCE_WIDTH = 3
IDENTIFIER_PATTERN = re.compile(r"^(SI|RC|CM)-\d{4}-\d{2}-\d{3}$")


def _prefix(kind: str, value: datetime) -> str:
    """Return the year-month prefix for a document kind."""
    return f"{kind}-{value:%Y-%m}"


def _decode(identifier: str) -> int:
    """Extract the sequence number from a full document identifier."""
    return int(identifier.rsplit("-", 1)[1])


def _scan_maxima(
    session: Session,
    model: type[SQLModel],
    column_name: str,
    prefixes: Sequence[str],
) -> dict[str, int]:
    """Return the highest sequence seen for each requested year-month prefix."""
    maxima: dict[str, int] = {}
    column = getattr(model, column_name)

    for prefix in dict.fromkeys(prefixes):
        prefix_pattern = f"{prefix}-%"
        identifier_length = len(prefix) + 1 + SEQUENCE_WIDTH

        max_identifier = session.exec(
            select(func.max(column)).where(
                column.like(prefix_pattern),
                func.length(column) == identifier_length,
            )
        ).one()

        if isinstance(max_identifier, str) and IDENTIFIER_PATTERN.fullmatch(max_identifier):
            maxima[prefix] = _decode(max_identifier)

    return maxima


def generate_number(
    session: Session,
    model: type[SQLModel],
    column_name: str,
    kind: str,
    value: datetime | None = None,
) -> str:
    """Generate the next sequential document number for a kind and month."""
    effective_value = value or datetime.now()
    prefix = _prefix(kind, effective_value)
    maxima = _scan_maxima(session, model, column_name, [prefix])
    next_value = maxima.get(prefix, 0) + 1
    return f"{prefix}-{next_value:03d}"


def generate_invoice_number(session: Session, value: datetime | None = None) -> str:
    """Generate the next sales invoice number (``SI-YYYY-MM-NNN``)."""
    from src.models import Invoice

    return generate_number(session, Invoice, "invoice_number", "SI", value)


def generate_receipt_number(session: Session, value: datetime | None = None) -> str:
    """Generate the next receipt number (``RC-YYYY-MM-NNN``)."""
    from src.models import Receipt

    return generate_number(session, Receipt, "receipt_number", "RC", value)


def generate_credit_memo_number(session: Session, value: datetime | None = None) -> str:
    """Generate the next credit memo number (``CM-YYYY-MM-NNN``)."""
    from src.models import CreditMemo

    return generate_number(session, CreditMemo, "credit_memo_number", "CM", value)
