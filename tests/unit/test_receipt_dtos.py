"""Baseline tests for the receipt DTOs."""

from datetime import datetime

from pydantic import ValidationError
import pytest

from src.dto.receipt_dto import (
    ReceiptAllocationDto,
    ReceiptCreateDto,
    ReceiptResponseDto,
)


def _valid_receipt_payload() -> dict[str, object]:
    return {
        "customer_id": "cust-123",
        "payment_date": datetime(2026, 8, 5),
        "amount": 500.0,
        "allocations": [{"invoice_id": "inv-1", "amount": 500.0}],
        "remarks": "Payment for inv-1",
    }


def test_receipt_create_accepts_valid_payload() -> None:
    dto = ReceiptCreateDto.model_validate(_valid_receipt_payload())
    assert dto.amount == 500.0
    assert len(dto.allocations) == 1
    assert dto.allocations[0].invoice_id == "inv-1"


def test_receipt_create_defaults_to_empty_allocations() -> None:
    dto = ReceiptCreateDto.model_validate(
        {"customer_id": "cust-123", "payment_date": datetime(2026, 8, 5), "amount": 100.0}
    )
    assert dto.allocations == []


def test_receipt_create_rejects_zero_amount() -> None:
    with pytest.raises(ValidationError, match="Amount must be greater than 0"):
        ReceiptCreateDto.model_validate(_valid_receipt_payload() | {"amount": 0})


def test_receipt_create_rejects_negative_amount() -> None:
    with pytest.raises(ValidationError, match="Amount must be greater than 0"):
        ReceiptCreateDto.model_validate(_valid_receipt_payload() | {"amount": -10})


def test_receipt_allocation_rejects_empty_invoice_id() -> None:
    with pytest.raises(ValidationError, match="Value cannot be empty"):
        ReceiptAllocationDto.model_validate({"invoice_id": " ", "amount": 100.0})


def test_receipt_allocation_rejects_negative_amount() -> None:
    with pytest.raises(ValidationError, match="Amount must be greater than 0"):
        ReceiptAllocationDto.model_validate({"invoice_id": "inv-1", "amount": -5})


def test_receipt_response_dto_roundtrip() -> None:
    payload = {
        "id": "rcpt-1",
        "receipt_number": "RC-202608-001",
        "customer_id": "cust-123",
        "payment_date": "2026-08-05T00:00:00",
        "amount": 500.0,
        "unallocated_amount": 0.0,
        "remarks": None,
        "gl_post_stub": None,
        "allocations": [{"id": "al-1", "invoice_id": "inv-1", "amount": 500.0}],
        "created_at": "2026-08-05T00:00:00",
        "updated_at": "2026-08-05T00:00:00",
    }
    dto = ReceiptResponseDto.model_validate(payload)
    assert dto.unallocated_amount == 0.0
    assert dto.receipt_number == "RC-202608-001"


def test_receipt_response_dto_rejects_negative_unallocated() -> None:
    payload = {
        "id": "rcpt-1",
        "receipt_number": "RC-202608-001",
        "customer_id": "cust-123",
        "payment_date": "2026-08-05T00:00:00",
        "amount": 500.0,
        "unallocated_amount": -1.0,
        "remarks": None,
        "gl_post_stub": None,
        "allocations": [],
        "created_at": "2026-08-05T00:00:00",
        "updated_at": "2026-08-05T00:00:00",
    }
    with pytest.raises(ValidationError, match="Amount cannot be negative"):
        ReceiptResponseDto.model_validate(payload)
