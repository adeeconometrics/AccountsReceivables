"""Baseline tests for the credit memo DTOs."""

from datetime import datetime

from pydantic import ValidationError
import pytest

from src.dataenum import CreditMemoStatusEnum
from src.dto.credit_memo_dto import (
    CreditMemoCreateDto,
    CreditMemoResponseDto,
    CreditMemoUpdateDto,
)


def _valid_credit_memo_payload() -> dict[str, object]:
    return {
        "customer_id": "cust-123",
        "invoice_id": "inv-1",
        "credit_date": datetime(2026, 8, 6),
        "amount": 200.0,
        "reason": "Price adjustment",
    }


def test_credit_memo_create_accepts_valid_payload() -> None:
    dto = CreditMemoCreateDto.model_validate(_valid_credit_memo_payload())
    assert dto.amount == 200.0
    assert dto.invoice_id == "inv-1"
    assert dto.reason == "Price adjustment"


def test_credit_memo_create_allows_standalone_memo() -> None:
    dto = CreditMemoCreateDto.model_validate(
        {
            "customer_id": "cust-123",
            "credit_date": datetime(2026, 8, 6),
            "amount": 200.0,
        }
    )
    assert dto.invoice_id is None
    assert dto.reason is None


def test_credit_memo_create_rejects_zero_amount() -> None:
    with pytest.raises(ValidationError, match="Amount must be greater than 0"):
        CreditMemoCreateDto.model_validate(_valid_credit_memo_payload() | {"amount": 0})


def test_credit_memo_create_rejects_blank_reason_when_provided() -> None:
    with pytest.raises(ValidationError, match="cannot be empty"):
        CreditMemoCreateDto.model_validate(_valid_credit_memo_payload() | {"reason": "  "})


def test_credit_memo_create_rejects_empty_customer_id() -> None:
    with pytest.raises(ValidationError, match="Value cannot be empty"):
        CreditMemoCreateDto.model_validate(_valid_credit_memo_payload() | {"customer_id": " "})


def test_credit_memo_update_accepts_status_string() -> None:
    dto = CreditMemoUpdateDto.model_validate({"status": "issued"})
    assert dto.status == CreditMemoStatusEnum.issued


def test_credit_memo_update_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        CreditMemoUpdateDto.model_validate({"amount": 999.0})


def test_credit_memo_response_dto_roundtrip() -> None:
    payload = {
        "id": "cm-1",
        "credit_memo_number": "CM-202608-001",
        "customer_id": "cust-123",
        "invoice_id": "inv-1",
        "credit_date": "2026-08-06T00:00:00",
        "amount": 200.0,
        "reason": None,
        "status": CreditMemoStatusEnum.issued,
        "gl_post_stub": None,
        "created_at": "2026-08-06T00:00:00",
        "updated_at": "2026-08-06T00:00:00",
    }
    dto = CreditMemoResponseDto.model_validate(payload)
    assert dto.status == CreditMemoStatusEnum.issued
