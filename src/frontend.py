"""Jinja2 page routes for the AR module frontend.

Adapted from the TiezAccountingWebApp frontend pattern, but served directly
from FastAPI (single process per worktree for the demo).
"""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

router = APIRouter(tags=["pages"])

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

PAGE_TITLES = {
    "dashboard": "Dashboard",
    "customers": "Customers",
    "invoices": "Invoices",
    "receipts": "Collections",
    "aging": "Aging Report",
}


def _render(request: Request, page: str) -> HTMLResponse:
    """Render a page template with the shared nav context."""
    return templates.TemplateResponse(
        request,
        f"{page}.html",
        {"page": page, "page_title": PAGE_TITLES[page], "nav": PAGE_TITLES},
    )


@router.get("/", response_class=HTMLResponse)
def dashboard_page(request: Request) -> HTMLResponse:
    """Dashboard page: key counts and aging totals."""
    return _render(request, "dashboard")


@router.get("/customers", response_class=HTMLResponse)
def customers_page(request: Request) -> HTMLResponse:
    """Customer master page."""
    return _render(request, "customers")


@router.get("/invoices", response_class=HTMLResponse)
def invoices_page(request: Request) -> HTMLResponse:
    """Sales invoice page."""
    return _render(request, "invoices")


@router.get("/receipts", response_class=HTMLResponse)
def receipts_page(request: Request) -> HTMLResponse:
    """Collections page."""
    return _render(request, "receipts")


@router.get("/aging", response_class=HTMLResponse)
def aging_page(request: Request) -> HTMLResponse:
    """Aging report page."""
    return _render(request, "aging")
