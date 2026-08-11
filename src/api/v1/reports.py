"""Report endpoints for the AR module: aging data view and PDF documents."""

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlmodel import Session

from src.db import get_session
from src.dto.report_dto import (
    AgingCustomerSummaryDto,
    AgingReportDto,
    AgingRowDto,
)
from src.models import CreditMemo, Invoice
from src.reports.aging import compute_aging
from src.reports.aging_pdf import render_aging_pdf
from src.reports.bill import render_bill_pdf
from src.reports.credit_memo import render_credit_memo_pdf

router = APIRouter(tags=["reports"])


def _to_aging_dto(as_of: date, session: Session) -> AgingReportDto:
    """Compute the aging report and map it to its response DTO."""
    report = compute_aging(session, as_of)
    return AgingReportDto(
        as_of=report.as_of,
        rows=[
            AgingRowDto(
                customer_id=row.customer_id,
                customer_code=row.customer_code,
                customer_name=row.customer_name,
                invoice_id=row.invoice_id,
                invoice_number=row.invoice_number,
                invoice_date=row.invoice_date,
                due_date=row.due_date,
                days_overdue=row.days_overdue,
                bucket=row.bucket,
                balance=row.balance,
            )
            for row in report.rows
        ],
        customer_summaries=[
            AgingCustomerSummaryDto(
                customer_id=summary.customer_id,
                code=summary.code,
                name=summary.name,
                buckets=summary.buckets,
                total=summary.total,
            )
            for summary in report.customer_summaries
        ],
        totals=report.totals,
    )


@router.get("/reports/aging", response_model=AgingReportDto)
def get_aging_report(
    as_of: Optional[date] = None,
    session: Session = Depends(get_session),
) -> AgingReportDto:
    """Return the AR aging data view as of a date (default: today)."""
    return _to_aging_dto(as_of or date.today(), session)


@router.get("/reports/aging/pdf")
def get_aging_report_pdf(
    as_of: Optional[date] = None,
    session: Session = Depends(get_session),
) -> Response:
    """Return the aging report as a PDF document (inline so the browser renders it)."""
    report = compute_aging(session, as_of or date.today())
    content = render_aging_pdf(report)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="aging_{report.as_of}.pdf"'},
    )


@router.get("/invoices/{invoice_id}/pdf")
def get_invoice_pdf(invoice_id: str, session: Session = Depends(get_session)) -> Response:
    """Return a sales invoice as a PDF document (inline so the browser renders it)."""
    invoice = session.get(Invoice, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
    content = render_bill_pdf(invoice)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{invoice.invoice_number}.pdf"'},
    )


@router.get("/credit_memos/{credit_memo_id}/pdf")
def get_credit_memo_pdf(credit_memo_id: str, session: Session = Depends(get_session)) -> Response:
    """Return a credit memo as a PDF document (inline so the browser renders it)."""
    memo = session.get(CreditMemo, credit_memo_id)
    if memo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Credit memo not found")
    content = render_credit_memo_pdf(memo)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{memo.credit_memo_number}.pdf"'},
    )
