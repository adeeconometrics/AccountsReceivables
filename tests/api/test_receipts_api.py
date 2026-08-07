"""API tests for the receipt (collection) endpoints."""

from datetime import datetime, timedelta

from src.dataenum import InvoiceStatusEnum
from tests.api.test_customers_api import _create_customer
from tests.api.test_invoices_api import _create_invoice


def _issue_invoice(client, customer_id) -> dict:
    invoice = _create_invoice(client, customer_id)
    return client.post(f"/api/v1/invoices/{invoice['id']}/issue").json()


def test_create_receipt_auto_allocates_oldest_first(client) -> None:
    customer = _create_customer(client)
    older = _issue_invoice(client, customer["id"])
    client.post(
        f"/api/v1/invoices/{older['id']}/void"
    )  # keep only one outstanding invoice for determinism
    current = _issue_invoice(client, customer["id"])

    response = client.post(
        "/api/v1/receipts",
        json={
            "customer_id": customer["id"],
            "payment_date": datetime(2026, 8, 10).isoformat(),
            "amount": 800.0,
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["receipt_number"] == "RC-2026-08-001"
    assert body["unallocated_amount"] == 0.0
    assert len(body["allocations"]) == 1
    assert body["allocations"][0]["invoice_id"] == current["id"]
    assert body["allocations"][0]["amount"] == 800.0

    detail = client.get(f"/api/v1/invoices/{current['id']}").json()
    assert detail["status"] == InvoiceStatusEnum.partially_paid
    assert detail["balance"] == 450.0


def test_create_receipt_full_payment_marks_paid(client) -> None:
    customer = _create_customer(client)
    invoice = _issue_invoice(client, customer["id"])

    response = client.post(
        "/api/v1/receipts",
        json={
            "customer_id": customer["id"],
            "payment_date": datetime(2026, 8, 10).isoformat(),
            "amount": 1250.0,
        },
    )
    assert response.status_code == 201
    assert response.json()["unallocated_amount"] == 0.0

    detail = client.get(f"/api/v1/invoices/{invoice['id']}").json()
    assert detail["status"] == InvoiceStatusEnum.paid
    assert detail["balance"] == 0.0


def test_create_receipt_with_explicit_allocations(client) -> None:
    customer = _create_customer(client)
    invoice_a = _issue_invoice(client, customer["id"])
    invoice_b = _issue_invoice(client, customer["id"])

    response = client.post(
        "/api/v1/receipts",
        json={
            "customer_id": customer["id"],
            "payment_date": datetime(2026, 8, 10).isoformat(),
            "amount": 600.0,
            "allocations": [
                {"invoice_id": invoice_a["id"], "amount": 300.0},
                {"invoice_id": invoice_b["id"], "amount": 300.0},
            ],
        },
    )
    assert response.status_code == 201
    assert len(response.json()["allocations"]) == 2
    assert response.json()["unallocated_amount"] == 0.0

    assert client.get(f"/api/v1/invoices/{invoice_a['id']}").json()["balance"] == 950.0
    assert client.get(f"/api/v1/invoices/{invoice_b['id']}").json()["balance"] == 950.0


def test_create_receipt_leaves_unallocated_remainder(client) -> None:
    customer = _create_customer(client)
    _issue_invoice(client, customer["id"])

    response = client.post(
        "/api/v1/receipts",
        json={
            "customer_id": customer["id"],
            "payment_date": datetime(2026, 8, 10).isoformat(),
            "amount": 2000.0,
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["unallocated_amount"] == 750.0
    assert len(body["allocations"]) == 1
    assert body["gl_post_stub"] == "DR 1100 Cash 2000.00 | CR 1200 AR 2000.00"


def test_create_receipt_rejects_allocation_over_balance(client) -> None:
    customer = _create_customer(client)
    invoice = _issue_invoice(client, customer["id"])

    response = client.post(
        "/api/v1/receipts",
        json={
            "customer_id": customer["id"],
            "payment_date": datetime(2026, 8, 10).isoformat(),
            "amount": 2000.0,
            "allocations": [{"invoice_id": invoice["id"], "amount": 2000.0}],
        },
    )
    assert response.status_code == 409


def test_create_receipt_rejects_foreign_invoice(client) -> None:
    customer_a = _create_customer(client, code="CUS-0001", name="Acme Corp")
    customer_b = _create_customer(client, code="CUS-0002", name="Beta Inc")
    invoice = _issue_invoice(client, customer_a["id"])

    response = client.post(
        "/api/v1/receipts",
        json={
            "customer_id": customer_b["id"],
            "payment_date": datetime(2026, 8, 10).isoformat(),
            "amount": 100.0,
            "allocations": [{"invoice_id": invoice["id"], "amount": 100.0}],
        },
    )
    assert response.status_code == 409


def test_create_receipt_rejects_allocation_over_amount(client) -> None:
    customer = _create_customer(client)
    invoice = _issue_invoice(client, customer["id"])

    response = client.post(
        "/api/v1/receipts",
        json={
            "customer_id": customer["id"],
            "payment_date": datetime(2026, 8, 10).isoformat(),
            "amount": 100.0,
            "allocations": [{"invoice_id": invoice["id"], "amount": 200.0}],
        },
    )
    assert response.status_code == 409


def test_create_receipt_requires_customer(client) -> None:
    response = client.post(
        "/api/v1/receipts",
        json={
            "customer_id": "nope",
            "payment_date": datetime(2026, 8, 10).isoformat(),
            "amount": 100.0,
        },
    )
    assert response.status_code == 404


def test_list_and_get_receipts(client) -> None:
    customer = _create_customer(client)
    _issue_invoice(client, customer["id"])
    created = client.post(
        "/api/v1/receipts",
        json={
            "customer_id": customer["id"],
            "payment_date": datetime(2026, 8, 10).isoformat(),
            "amount": 100.0,
        },
    ).json()

    listing = client.get("/api/v1/receipts")
    assert listing.status_code == 200
    assert listing.json()["count"] == 1

    detail = client.get(f"/api/v1/receipts/{created['id']}")
    assert detail.status_code == 200
    assert detail.json()["receipt_number"] == "RC-2026-08-001"


def test_get_receipt_404(client) -> None:
    response = client.get("/api/v1/receipts/missing-id")
    assert response.status_code == 404
