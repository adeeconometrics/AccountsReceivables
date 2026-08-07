"""API tests for the report endpoints."""

from datetime import date, datetime, timedelta

from src.dataenum import InvoiceStatusEnum
from tests.api.test_customers_api import _create_customer
from tests.api.test_invoices_api import _create_invoice


def _issued_invoice(client, customer_id, due_date: datetime) -> dict:
    invoice = _create_invoice(
        client,
        customer_id,
        invoice_date=(due_date - timedelta(days=30)).isoformat(),
        due_date=due_date.isoformat(),
    )
    return client.post(f"/api/v1/invoices/{invoice['id']}/issue").json()


def test_aging_report_data_view(client) -> None:
    customer = _create_customer(client)
    _issued_invoice(client, customer["id"], datetime(2026, 8, 31))
    _issued_invoice(client, customer["id"], datetime(2026, 6, 30))

    response = client.get("/api/v1/reports/aging", params={"as_of": "2026-08-31"})
    assert response.status_code == 200
    body = response.json()
    assert body["as_of"] == "2026-08-31"
    assert len(body["rows"]) == 2
    assert body["totals"]["0_30"] == 1250.0
    assert body["totals"]["61_90"] == 1250.0
    assert len(body["customer_summaries"]) == 1
    summary = body["customer_summaries"][0]
    assert summary["code"] == customer["code"]
    assert summary["total"] == 2500.0


def test_aging_report_excludes_paid_and_draft(client) -> None:
    customer = _create_customer(client)
    invoice = _create_invoice(client, customer["id"])
    client.post(f"/api/v1/invoices/{invoice['id']}/issue")
    client.post(
        "/api/v1/receipts",
        json={
            "customer_id": customer["id"],
            "payment_date": datetime(2026, 8, 10).isoformat(),
            "amount": 1250.0,
        },
    )
    _create_invoice(client, customer["id"])  # draft, never issued

    response = client.get("/api/v1/reports/aging")
    assert response.json()["rows"] == []


def test_invoice_pdf_endpoint(client) -> None:
    customer = _create_customer(client)
    invoice = _create_invoice(client, customer["id"])
    response = client.get(f"/api/v1/invoices/{invoice['id']}/pdf")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_credit_memo_pdf_endpoint(client) -> None:
    customer = _create_customer(client)
    created = client.post(
        "/api/v1/credit_memos",
        json={
            "customer_id": customer["id"],
            "credit_date": datetime(2026, 8, 6).isoformat(),
            "amount": 200.0,
            "reason": "Price adjustment",
        },
    ).json()
    response = client.get(f"/api/v1/credit_memos/{created['id']}/pdf")
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")


def test_aging_pdf_endpoint(client) -> None:
    customer = _create_customer(client)
    _issued_invoice(client, customer["id"], datetime(2026, 7, 31))
    response = client.get("/api/v1/reports/aging/pdf", params={"as_of": "2026-08-31"})
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")


def test_invoice_pdf_404(client) -> None:
    response = client.get("/api/v1/invoices/missing-id/pdf")
    assert response.status_code == 404
