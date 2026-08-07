"""Baseline tests for the invoice DTOs."""

from datetime import datetime

from pydantic import ValidationError
import pytest

from src.dataenum import InvoiceStatusEnum
from src.dto.invoice_dto import (
    InvoiceCreateDto,
    InvoiceLineCreateDto,
    InvoiceUpdateDto,
)


def _valid_line_payload() -> dict[str, object]:
    return {"description": "Consulting", "quantity": 2, "unit_price": 500.0, "amount": 1000.0}


def _valid_invoice_payload() -> dict[str, object]:
    return {
        "customer_id": "cust-123",
        "invoice_date": datetime(2026, 8, 1),
        "due_date": datetime(2026, 8, 31),
        "lines": [_valid_line_payload()],
        "remarks": "Net 30",
    }


def test_invoice_line_create_accepts_valid_payload() -> None:
    dto = InvoiceLineCreateDto.model_validate(_valid_line_payload())
    assert dto.description == "Consulting"
    assert dto.quantity == 2
    assert dto.amount == 1000.0


def test_invoice_line_create_rejects_empty_description() -> None:
    with pytest.raises(ValidationError, match="Description cannot be empty"):
        InvoiceLineCreateDto.model_validate(_valid_line_payload() | {"description": "  "})


def test_invoice_line_create_rejects_zero_quantity() -> None:
    with pytest.raises(ValidationError, match="quantity"):
        InvoiceLineCreateDto.model_validate(_valid_line_payload() | {"quantity": 0})


def test_invoice_line_create_rejects_negative_unit_price() -> None:
    with pytest.raises(ValidationError, match="unit_price"):
        InvoiceLineCreateDto.model_validate(_valid_line_payload() | {"unit_price": -1})


def test_invoice_line_create_rejects_negative_amount() -> None:
    with pytest.raises(ValidationError, match="Amount cannot be negative"):
        InvoiceLineCreateDto.model_validate(_valid_line_payload() | {"amount": -5})


def test_invoice_create_accepts_valid_payload() -> None:
    dto = InvoiceCreateDto.model_validate(_valid_invoice_payload())
    assert dto.customer_id == "cust-123"
    assert len(dto.lines) == 1
    assert dto.remarks == "Net 30"


def test_invoice_create_rejects_empty_customer_id() -> None:
    with pytest.raises(ValidationError, match="Value cannot be empty"):
        InvoiceCreateDto.model_validate(_valid_invoice_payload() | {"customer_id": ""})


def test_invoice_create_rejects_missing_due_date() -> None:
    payload = dict(_valid_invoice_payload())
    del payload["due_date"]
    with pytest.raises(ValidationError, match="due_date"):
        InvoiceCreateDto.model_validate(payload)


def test_invoice_create_rejects_empty_lines() -> None:
    with pytest.raises(ValidationError, match="lines"):
        InvoiceCreateDto.model_validate(_valid_invoice_payload() | {"lines": []})


def test_invoice_update_accepts_status_string() -> None:
    dto = InvoiceUpdateDto.model_validate({"status": "issued"})
    assert dto.status == InvoiceStatusEnum.issued


def test_invoice_update_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        InvoiceUpdateDto.model_validate({"total_amount": 100.0})


def test_invoice_update_rejects_invalid_status() -> None:
    with pytest.raises(ValidationError):
        InvoiceUpdateDto.model_validate({"status": "paid_twice"})
