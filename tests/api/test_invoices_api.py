"""API tests for the invoice endpoints."""

from datetime import datetime, timedelta

from src.dataenum import InvoiceStatusEnum
from tests.api.test_customers_api import _create_customer


def _create_invoice(client, customer_id, **overrides) -> dict:
    payload = {
        "customer_id": customer_id,
        "invoice_date": datetime(2026, 8, 1).isoformat(),
        "due_date": datetime(2026, 8, 31).isoformat(),
        "lines": [
            {
                "description": "Consulting",
                "quantity": 2,
                "unit_price": 500.0,
                "amount": 1000.0,
                "gl_account_code": "4100",
            },
            {
                "description": "Travel",
                "quantity": 1,
                "unit_price": 250.0,
                "amount": 250.0,
                "gl_account_code": "4101",
            },
        ],
        "remarks": "Net 30",
    }
    payload.update(overrides)
    response = client.post("/api/v1/invoices", json=payload)
    assert response.status_code == 201
    return response.json()


def test_create_invoice_computes_totals(client) -> None:
    customer = _create_customer(client)
    body = _create_invoice(client, customer["id"])

    assert body["invoice_number"] == "SI-2026-08-001"
    assert body["status"] == InvoiceStatusEnum.draft
    assert body["total_amount"] == 1250.0
    assert body["balance"] == 1250.0
    assert len(body["lines"]) == 2
    assert body["lines"][0]["amount"] == 1000.0
    assert body["gl_post_stub"] is None


def test_create_invoice_recomputes_line_amount(client) -> None:
    customer = _create_customer(client)
    body = _create_invoice(
        client,
        customer["id"],
        lines=[{"description": "Gadgets", "quantity": 3, "unit_price": 10.5, "amount": 9999.0}],
    )
    assert body["lines"][0]["amount"] == 31.5
    assert body["total_amount"] == 31.5


def test_create_invoice_requires_existing_customer(client) -> None:
    response = client.post(
        "/api/v1/invoices",
        json={
            "customer_id": "nope",
            "invoice_date": datetime(2026, 8, 1).isoformat(),
            "due_date": datetime(2026, 8, 31).isoformat(),
            "lines": [{"description": "X", "quantity": 1, "unit_price": 1.0, "amount": 1.0}],
        },
    )
    assert response.status_code == 404


def test_list_invoices_with_filters(client) -> None:
    customer = _create_customer(client)
    invoice = _create_invoice(client, customer["id"])

    issued = client.post(f"/api/v1/invoices/{invoice['id']}/issue").json()

    all_response = client.get("/api/v1/invoices")
    assert all_response.json()["count"] == 1

    filtered = client.get("/api/v1/invoices", params={"status": "issued"})
    assert filtered.json()["count"] == 1

    overdue = client.get("/api/v1/invoices", params={"overdue": "true"})
    assert overdue.json()["count"] == 0

    paid_response = client.get("/api/v1/invoices", params={"status": "draft"})
    assert paid_response.json()["count"] == 0
    assert issued["status"] == InvoiceStatusEnum.issued


def test_get_invoice_detail(client) -> None:
    customer = _create_customer(client)
    invoice = _create_invoice(client, customer["id"])
    response = client.get(f"/api/v1/invoices/{invoice['id']}")
    assert response.status_code == 200
    assert response.json()["invoice_number"] == "SI-2026-08-001"


def test_get_invoice_404(client) -> None:
    response = client.get("/api/v1/invoices/missing-id")
    assert response.status_code == 404


def test_issue_invoice_sets_stub_and_status(client) -> None:
    customer = _create_customer(client)
    invoice = _create_invoice(client, customer["id"])

    response = client.post(f"/api/v1/invoices/{invoice['id']}/issue")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == InvoiceStatusEnum.issued
    assert "DR 1200 AR 1250.00" in body["gl_post_stub"]
    assert "CR 4100,4101 Income 1250.00" in body["gl_post_stub"]


def test_issue_invoice_twice_conflicts(client) -> None:
    customer = _create_customer(client)
    invoice = _create_invoice(client, customer["id"])
    client.post(f"/api/v1/invoices/{invoice['id']}/issue")
    response = client.post(f"/api/v1/invoices/{invoice['id']}/issue")
    assert response.status_code == 409


def test_void_issued_invoice(client) -> None:
    customer = _create_customer(client)
    invoice = _create_invoice(client, customer["id"])
    client.post(f"/api/v1/invoices/{invoice['id']}/issue")

    response = client.post(f"/api/v1/invoices/{invoice['id']}/void")
    assert response.status_code == 200
    assert response.json()["status"] == InvoiceStatusEnum.void


def test_void_invoice_with_payments_conflicts(client) -> None:
    customer = _create_customer(client)
    invoice = _create_invoice(client, customer["id"])
    client.post(f"/api/v1/invoices/{invoice['id']}/issue")
    client.post(
        "/api/v1/receipts",
        json={
            "customer_id": customer["id"],
            "payment_date": datetime(2026, 8, 5).isoformat(),
            "amount": 500.0,
            "allocations": [{"invoice_id": invoice["id"], "amount": 500.0}],
        },
    )
    response = client.post(f"/api/v1/invoices/{invoice['id']}/void")
    assert response.status_code == 409


def test_void_draft_invoice_conflicts(client) -> None:
    customer = _create_customer(client)
    invoice = _create_invoice(client, customer["id"])
    response = client.post(f"/api/v1/invoices/{invoice['id']}/void")
    assert response.status_code == 409


def test_update_invoice_remarks(client) -> None:
    customer = _create_customer(client)
    invoice = _create_invoice(client, customer["id"])
    response = client.put(
        f"/api/v1/invoices/{invoice['id']}",
        json={"remarks": "Urgent"},
    )
    assert response.status_code == 200
    assert response.json()["remarks"] == "Urgent"
    assert response.json()["total_amount"] == 1250.0
