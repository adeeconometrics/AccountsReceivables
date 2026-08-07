"""Baseline tests for the customer DTOs."""

from pydantic import ValidationError
import pytest

from src.dataenum import CustomerStatusEnum
from src.dto.customer_dto import (
    CustomerCreateDto,
    CustomerListResponseDto,
    CustomerResponseDto,
    CustomerUpdateDto,
)


def _valid_customer_payload() -> dict[str, object]:
    return {
        "code": "CUS-0001",
        "name": "Acme Corp",
        "tin": "123-456-789",
        "address": "1 Main St",
        "contact_number": "555-0100",
        "email": "billing@acme.test",
        "credit_terms_days": 15,
    }


def test_customer_create_accepts_valid_payload() -> None:
    dto = CustomerCreateDto.model_validate(_valid_customer_payload())
    assert dto.code == "CUS-0001"
    assert dto.name == "Acme Corp"
    assert dto.credit_terms_days == 15


def test_customer_create_has_sensible_defaults() -> None:
    dto = CustomerCreateDto.model_validate({"code": "CUS-0002", "name": "Beta Inc"})
    assert dto.credit_terms_days == 30
    assert dto.tin is None
    assert dto.email is None


def test_customer_create_rejects_empty_name() -> None:
    with pytest.raises(ValidationError, match="Value cannot be empty"):
        CustomerCreateDto.model_validate({"code": "CUS-0001", "name": "   "})


def test_customer_create_rejects_empty_code() -> None:
    with pytest.raises(ValidationError, match="Value cannot be empty"):
        CustomerCreateDto.model_validate({"code": "", "name": "Acme Corp"})


def test_customer_create_rejects_negative_credit_terms() -> None:
    with pytest.raises(ValidationError, match="credit_terms_days"):
        CustomerCreateDto.model_validate(_valid_customer_payload() | {"credit_terms_days": -5})


def test_customer_create_strips_whitespace() -> None:
    dto = CustomerCreateDto.model_validate(_valid_customer_payload() | {"name": "  Acme Corp  "})
    assert dto.name == "Acme Corp"


def test_customer_update_allows_optional_status() -> None:
    dto = CustomerUpdateDto.model_validate({"status": "closed"})
    assert dto.status == CustomerStatusEnum.closed


def test_customer_update_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        CustomerUpdateDto.model_validate({"name": "Acme", "bogus": 1})


def test_customer_update_rejects_invalid_status() -> None:
    with pytest.raises(ValidationError):
        CustomerUpdateDto.model_validate({"status": "unknown"})


def test_customer_update_rejects_empty_name_when_provided() -> None:
    with pytest.raises(ValidationError, match="cannot be empty"):
        CustomerUpdateDto.model_validate({"name": "  "})


def test_customer_response_dto_roundtrip() -> None:
    payload = {
        "id": "abc-123",
        "code": "CUS-0001",
        "name": "Acme Corp",
        "tin": None,
        "address": None,
        "contact_number": None,
        "email": None,
        "credit_terms_days": 30,
        "status": CustomerStatusEnum.active,
        "created_at": "2026-08-07T00:00:00",
        "updated_at": "2026-08-07T00:00:00",
    }
    dto = CustomerResponseDto.model_validate(payload)
    assert dto.status == CustomerStatusEnum.active


def test_customer_list_response_dto_roundtrip() -> None:
    payload = {
        "customers": [
            {
                "id": "abc-123",
                "code": "CUS-0001",
                "name": "Acme Corp",
                "tin": None,
                "address": None,
                "contact_number": None,
                "email": None,
                "credit_terms_days": 30,
                "status": CustomerStatusEnum.active,
                "created_at": "2026-08-07T00:00:00",
                "updated_at": "2026-08-07T00:00:00",
            }
        ],
        "count": 1,
    }
    dto = CustomerListResponseDto.model_validate(payload)
    assert dto.count == 1
