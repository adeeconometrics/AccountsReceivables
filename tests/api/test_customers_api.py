"""API tests for the customer endpoints."""

from src.dataenum import CustomerStatusEnum


def _create_customer(client, **overrides) -> dict:
    payload = {
        "code": "CUS-0001",
        "name": "Acme Corp",
        "tin": "123-456-789",
        "address": "1 Main St",
        "contact_number": "555-0100",
        "email": "billing@acme.test",
        "credit_terms_days": 15,
    }
    payload.update(overrides)
    response = client.post("/api/v1/customers", json=payload)
    assert response.status_code == 201
    return response.json()


def test_create_customer(client) -> None:
    body = _create_customer(client)
    assert body["code"] == "CUS-0001"
    assert body["name"] == "Acme Corp"
    assert body["status"] == CustomerStatusEnum.active
    assert body["credit_terms_days"] == 15
    assert body["id"]


def test_create_customer_rejects_duplicate_code(client) -> None:
    _create_customer(client)
    response = client.post(
        "/api/v1/customers",
        json={"code": "CUS-0001", "name": "Other Co"},
    )
    assert response.status_code == 409


def test_create_customer_validates_payload(client) -> None:
    response = client.post("/api/v1/customers", json={"code": "", "name": "  "})
    assert response.status_code == 422


def test_list_customers_with_filters(client) -> None:
    _create_customer(client, code="CUS-0001", name="Acme Corp")
    _create_customer(client, code="CUS-0002", name="Beta Inc")
    _create_customer(client, code="CUS-0003", name="Gamma Ltd", credit_terms_days=30)

    all_response = client.get("/api/v1/customers")
    assert all_response.status_code == 200
    assert all_response.json()["count"] == 3

    search_response = client.get("/api/v1/customers", params={"q": "acme"})
    assert search_response.json()["count"] == 1
    assert search_response.json()["customers"][0]["code"] == "CUS-0001"


def test_get_customer_by_id(client) -> None:
    created = _create_customer(client)
    response = client.get(f"/api/v1/customers/{created['id']}")
    assert response.status_code == 200
    assert response.json()["code"] == "CUS-0001"


def test_get_customer_404(client) -> None:
    response = client.get("/api/v1/customers/missing-id")
    assert response.status_code == 404
    assert response.json()["detail"] == "Customer not found"


def test_update_customer_applies_only_provided_fields(client) -> None:
    created = _create_customer(client)
    response = client.put(
        f"/api/v1/customers/{created['id']}",
        json={"status": "closed", "credit_terms_days": 45},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == CustomerStatusEnum.closed
    assert body["credit_terms_days"] == 45
    assert body["name"] == "Acme Corp"


def test_update_customer_rejects_unknown_fields(client) -> None:
    created = _create_customer(client)
    response = client.put(
        f"/api/v1/customers/{created['id']}",
        json={"bogus": True},
    )
    assert response.status_code == 422


def test_update_customer_404(client) -> None:
    response = client.put("/api/v1/customers/missing-id", json={"name": "X"})
    assert response.status_code == 404
