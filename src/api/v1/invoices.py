"""Invoice (bill) endpoints for the AR module."""

from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session, select

from src.dataenum import InvoiceStatusEnum
from src.db import get_session
from src.dto.invoice_dto import (
    InvoiceCreateDto,
    InvoiceLineResponseDto,
    InvoiceListResponseDto,
    InvoiceResponseDto,
    InvoiceUpdateDto,
)
from src.generators import generate_invoice_number
from src.models import Invoice, InvoiceLine

router = APIRouter(prefix="/invoices", tags=["invoices"])

AR_ACCOUNT = "1200"
CASH_ACCOUNT = "1100"
SALES_RETURNS_ACCOUNT = "4105"


def _to_line_response(line: InvoiceLine) -> InvoiceLineResponseDto:
    """Map an invoice line to its response DTO."""
    return InvoiceLineResponseDto(
        id=line.id,
        description=line.description,
        quantity=line.quantity,
        unit_price=line.unit_price,
        amount=line.amount,
        gl_account_code=line.gl_account_code,
    )


def _to_response(invoice: Invoice) -> InvoiceResponseDto:
    """Map an invoice model to its response DTO."""
    return InvoiceResponseDto(
        id=invoice.id,
        invoice_number=invoice.invoice_number,
        customer_id=invoice.customer_id,
        invoice_date=invoice.invoice_date,
        due_date=invoice.due_date,
        status=invoice.status,
        total_amount=invoice.total_amount,
        balance=invoice.balance,
        remarks=invoice.remarks,
        gl_post_stub=invoice.gl_post_stub,
        lines=[_to_line_response(line) for line in invoice.lines],
        created_at=invoice.created_at,
        updated_at=invoice.updated_at,
    )


def _build_gl_post_stub(invoice: Invoice) -> str:
    """Return the expected DR/CR lines for issuing an invoice (GL is stubbed)."""
    income_codes = sorted({line.gl_account_code or "4100" for line in invoice.lines})
    return (
        f"DR {AR_ACCOUNT} AR {invoice.total_amount:.2f} | "
        f"CR {','.join(income_codes)} Income {invoice.total_amount:.2f}"
    )


@router.post("", response_model=InvoiceResponseDto, status_code=status.HTTP_201_CREATED)
def create_invoice(
    payload: InvoiceCreateDto, session: Session = Depends(get_session)
) -> InvoiceResponseDto:
    """Create a draft invoice.

    Line amounts are recomputed server-side as ``quantity * unit_price``;
    the client-supplied amount is not trusted.
    """
    from src.models import Customer

    if session.get(Customer, payload.customer_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer '{payload.customer_id}' not found",
        )

    total = 0.0
    lines = []
    for line_payload in payload.lines:
        amount = round(line_payload.quantity * line_payload.unit_price, 2)
        total += amount
        lines.append(
            InvoiceLine(
                description=line_payload.description,
                quantity=line_payload.quantity,
                unit_price=line_payload.unit_price,
                amount=amount,
                gl_account_code=line_payload.gl_account_code,
            )
        )

    invoice = Invoice(
        invoice_number=generate_invoice_number(session, payload.invoice_date),
        customer_id=payload.customer_id,
        invoice_date=payload.invoice_date,
        due_date=payload.due_date,
        total_amount=round(total, 2),
        balance=round(total, 2),
        remarks=payload.remarks,
        lines=lines,
    )
    session.add(invoice)
    session.commit()
    session.refresh(invoice)
    return _to_response(invoice)


def _get_invoice_or_404(session: Session, invoice_id: str) -> Invoice:
    """Load an invoice by id or raise 404."""
    invoice = session.get(Invoice, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
    return invoice


@router.get("", response_model=InvoiceListResponseDto)
def list_invoices(
    status_filter: Optional[InvoiceStatusEnum] = Query(default=None, alias="status"),
    customer_id: Optional[str] = None,
    overdue: Optional[bool] = None,
    session: Session = Depends(get_session),
) -> InvoiceListResponseDto:
    """List invoices, optionally filtered by status, customer, or overdue."""
    statement = select(Invoice).order_by(Invoice.invoice_date.desc())
    if status_filter is not None:
        statement = statement.where(Invoice.status == status_filter)
    if customer_id is not None:
        statement = statement.where(Invoice.customer_id == customer_id)
    if overdue:
        statement = statement.where(
            Invoice.status.in_([InvoiceStatusEnum.issued, InvoiceStatusEnum.partially_paid]),
            Invoice.balance > 0,
            Invoice.due_date < datetime.combine(date.today(), datetime.min.time()),
        )
    invoices = session.exec(statement).all()
    return InvoiceListResponseDto(
        invoices=[_to_response(invoice) for invoice in invoices],
        count=len(invoices),
    )


@router.get("/{invoice_id}", response_model=InvoiceResponseDto)
def get_invoice(invoice_id: str, session: Session = Depends(get_session)) -> InvoiceResponseDto:
    """Fetch a single invoice."""
    return _to_response(_get_invoice_or_404(session, invoice_id))


@router.put("/{invoice_id}", response_model=InvoiceResponseDto)
def update_invoice(
    invoice_id: str,
    payload: InvoiceUpdateDto,
    session: Session = Depends(get_session),
) -> InvoiceResponseDto:
    """Update invoice remarks/status (line edits are not supported in the MVP)."""
    invoice = _get_invoice_or_404(session, invoice_id)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(invoice, field, value)
    session.add(invoice)
    session.commit()
    session.refresh(invoice)
    return _to_response(invoice)


@router.post("/{invoice_id}/issue", response_model=InvoiceResponseDto)
def issue_invoice(invoice_id: str, session: Session = Depends(get_session)) -> InvoiceResponseDto:
    """Issue a draft invoice: marks it issued and stamps the GL post stub."""
    invoice = _get_invoice_or_404(session, invoice_id)
    if invoice.status != InvoiceStatusEnum.draft:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot issue invoice in status '{invoice.status}'",
        )
    invoice.status = InvoiceStatusEnum.issued
    invoice.gl_post_stub = _build_gl_post_stub(invoice)
    session.add(invoice)
    session.commit()
    session.refresh(invoice)
    return _to_response(invoice)


@router.post("/{invoice_id}/void", response_model=InvoiceResponseDto)
def void_invoice(invoice_id: str, session: Session = Depends(get_session)) -> InvoiceResponseDto:
    """Void an invoice. Only allowed while no payments have been applied."""
    invoice = _get_invoice_or_404(session, invoice_id)
    if invoice.status not in (InvoiceStatusEnum.issued, InvoiceStatusEnum.partially_paid):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot void invoice in status '{invoice.status}'",
        )
    if invoice.balance < invoice.total_amount:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot void an invoice with applied payments",
        )
    invoice.status = InvoiceStatusEnum.void
    session.add(invoice)
    session.commit()
    session.refresh(invoice)
    return _to_response(invoice)
