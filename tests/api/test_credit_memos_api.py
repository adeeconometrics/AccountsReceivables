"""API tests for the credit memo endpoints."""

from datetime import datetime

from src.dataenum import CreditMemoStatusEnum, InvoiceStatusEnum
from tests.api.test_customers_api import _create_customer
from tests.api.test_invoices_api import _create_invoice


def _create_memo(client, customer_id, **overrides) -> dict:
    payload = {
        "customer_id": customer_id,
        "credit_date": datetime(2026, 8, 6).isoformat(),
        "amount": 200.0,
        "reason": "Price adjustment",
    }
    payload.update(overrides)
    response = client.post("/api/v1/credit_memos", json=payload)
    assert response.status_code == 201
    return response.json()


def test_create_credit_memo(client) -> None:
    customer = _create_customer(client)
    body = _create_memo(client, customer["id"])
    assert body["credit_memo_number"] == "CM-2026-08-001"
    assert body["status"] == CreditMemoStatusEnum.draft
    assert body["invoice_id"] is None
    assert body["gl_post_stub"] is None


def test_create_credit_memo_linked_to_invoice(client) -> None:
    customer = _create_customer(client)
    invoice = _create_invoice(client, customer["id"])
    body = _create_memo(client, customer["id"], invoice_id=invoice["id"])
    assert body["invoice_id"] == invoice["id"]


def test_create_credit_memo_rejects_foreign_invoice(client) -> None:
    customer_a = _create_customer(client, code="CUS-0001", name="Acme Corp")
    customer_b = _create_customer(client, code="CUS-0002", name="Beta Inc")
    invoice = _create_invoice(client, customer_a["id"])

    response = client.post(
        "/api/v1/credit_memos",
        json={
            "customer_id": customer_b["id"],
            "credit_date": datetime(2026, 8, 6).isoformat(),
            "amount": 100.0,
            "invoice_id": invoice["id"],
        },
    )
    assert response.status_code == 409


def test_issue_credit_memo_reduces_invoice_balance(client) -> None:
    customer = _create_customer(client)
    invoice = _create_invoice(client, customer["id"])
    memo = _create_memo(client, customer["id"], invoice_id=invoice["id"])

    response = client.post(f"/api/v1/credit_memos/{memo['id']}/issue")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == CreditMemoStatusEnum.issued
    assert "DR 4105 Sales Returns 200.00" in body["gl_post_stub"]

    detail = client.get(f"/api/v1/invoices/{invoice['id']}").json()
    assert detail["status"] == InvoiceStatusEnum.partially_paid
    assert detail["balance"] == 1050.0


def test_issue_credit_memo_over_balance_conflicts(client) -> None:
    customer = _create_customer(client)
    invoice = _create_invoice(client, customer["id"])
    memo = _create_memo(client, customer["id"], invoice_id=invoice["id"], amount=5000.0)

    response = client.post(f"/api/v1/credit_memos/{memo['id']}/issue")
    assert response.status_code == 409


def test_void_credit_memo_restores_invoice_balance(client) -> None:
    customer = _create_customer(client)
    invoice = _create_invoice(client, customer["id"])
    memo = _create_memo(client, customer["id"], invoice_id=invoice["id"])

    client.post(f"/api/v1/credit_memos/{memo['id']}/issue")
    response = client.post(f"/api/v1/credit_memos/{memo['id']}/void")
    assert response.status_code == 200
    assert response.json()["status"] == CreditMemoStatusEnum.void

    detail = client.get(f"/api/v1/invoices/{invoice['id']}").json()
    assert detail["balance"] == 1250.0


def test_list_and_get_credit_memos(client) -> None:
    customer = _create_customer(client)
    memo = _create_memo(client, customer["id"])

    listing = client.get("/api/v1/credit_memos")
    assert listing.status_code == 200
    assert listing.json()["count"] == 1

    detail = client.get(f"/api/v1/credit_memos/{memo['id']}")
    assert detail.status_code == 200
    assert detail.json()["credit_memo_number"] == "CM-2026-08-001"


def test_get_credit_memo_404(client) -> None:
    response = client.get("/api/v1/credit_memos/missing-id")
    assert response.status_code == 404
