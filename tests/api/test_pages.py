"""Smoke tests for the frontend pages and static assets."""

import pytest

PAGE_ROUTES = [
    ("/", "Dashboard"),
    ("/customers", "Customers"),
    ("/invoices", "Invoices"),
    ("/receipts", "Collections"),
    ("/aging", "Aging Report"),
]


@pytest.mark.parametrize("path,title", PAGE_ROUTES)
def test_pages_render(client, path: str, title: str) -> None:
    response = client.get(path)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert title in response.text


def test_pages_share_nav(client) -> None:
    response = client.get("/invoices")
    assert 'href="/customers"' in response.text
    assert 'href="/aging"' in response.text


@pytest.mark.parametrize(
    "path,content_type",
    [
        ("/static/css/ar.css", "text/css"),
        ("/static/js/api-service.js", "text/javascript"),
        ("/static/js/invoices.js", "text/javascript"),
    ],
)
def test_static_assets_served(client, path: str, content_type: str) -> None:
    response = client.get(path)
    assert response.status_code == 200
    assert content_type in response.headers["content-type"]
