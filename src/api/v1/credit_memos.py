"""Credit memo endpoints for the AR module."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from src.dataenum import CreditMemoStatusEnum, InvoiceStatusEnum
from src.db import get_session
from src.dto.credit_memo_dto import (
    CreditMemoCreateDto,
    CreditMemoListResponseDto,
    CreditMemoResponseDto,
    CreditMemoUpdateDto,
)
from src.generators import generate_credit_memo_number
from src.models import CreditMemo, Customer, Invoice

router = APIRouter(prefix="/credit_memos", tags=["credit_memos"])

BALANCE_EPSILON = 0.005


def _to_response(memo: CreditMemo) -> CreditMemoResponseDto:
    """Map a credit memo model to its response DTO."""
    return CreditMemoResponseDto(
        id=memo.id,
        credit_memo_number=memo.credit_memo_number,
        customer_id=memo.customer_id,
        invoice_id=memo.invoice_id,
        credit_date=memo.credit_date,
        amount=memo.amount,
        reason=memo.reason,
        status=memo.status,
        gl_post_stub=memo.gl_post_stub,
        created_at=memo.created_at,
        updated_at=memo.updated_at,
    )


def _build_gl_post_stub(memo: CreditMemo) -> str:
    """Return the expected DR/CR lines for issuing a credit memo (GL is stubbed)."""
    return f"DR 4105 Sales Returns {memo.amount:.2f} | CR 1200 AR {memo.amount:.2f}"


def _recompute_invoice_status(invoice: Invoice) -> None:
    """Derive an invoice's status from its remaining balance."""
    if invoice.balance <= BALANCE_EPSILON:
        invoice.status = InvoiceStatusEnum.paid
    else:
        invoice.status = InvoiceStatusEnum.partially_paid


@router.post("", response_model=CreditMemoResponseDto, status_code=status.HTTP_201_CREATED)
def create_credit_memo(
    payload: CreditMemoCreateDto, session: Session = Depends(get_session)
) -> CreditMemoResponseDto:
    """Create a draft credit memo, optionally linked to an invoice."""
    customer = session.get(Customer, payload.customer_id)
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer '{payload.customer_id}' not found",
        )
    if payload.invoice_id is not None:
        invoice = session.get(Invoice, payload.invoice_id)
        if invoice is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Invoice '{payload.invoice_id}' not found",
            )
        if invoice.customer_id != payload.customer_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Credit memo invoice does not belong to the memo customer",
            )

    memo = CreditMemo(
        credit_memo_number=generate_credit_memo_number(session, payload.credit_date),
        customer_id=payload.customer_id,
        invoice_id=payload.invoice_id,
        credit_date=payload.credit_date,
        amount=payload.amount,
        reason=payload.reason,
    )
    session.add(memo)
    session.commit()
    session.refresh(memo)
    return _to_response(memo)


def _get_memo_or_404(session: Session, memo_id: str) -> CreditMemo:
    """Load a credit memo by id or raise 404."""
    memo = session.get(CreditMemo, memo_id)
    if memo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Credit memo not found")
    return memo


@router.get("", response_model=CreditMemoListResponseDto)
def list_credit_memos(
    customer_id: Optional[str] = None,
    session: Session = Depends(get_session),
) -> CreditMemoListResponseDto:
    """List credit memos, optionally filtered by customer."""
    statement = select(CreditMemo).order_by(CreditMemo.credit_date.desc())
    if customer_id is not None:
        statement = statement.where(CreditMemo.customer_id == customer_id)
    memos = session.exec(statement).all()
    return CreditMemoListResponseDto(
        credit_memos=[_to_response(memo) for memo in memos],
        count=len(memos),
    )


@router.get("/{credit_memo_id}", response_model=CreditMemoResponseDto)
def get_credit_memo(
    credit_memo_id: str, session: Session = Depends(get_session)
) -> CreditMemoResponseDto:
    """Fetch a single credit memo."""
    return _to_response(_get_memo_or_404(session, credit_memo_id))


@router.put("/{credit_memo_id}", response_model=CreditMemoResponseDto)
def update_credit_memo(
    credit_memo_id: str,
    payload: CreditMemoUpdateDto,
    session: Session = Depends(get_session),
) -> CreditMemoResponseDto:
    """Update credit memo remarks/status."""
    memo = _get_memo_or_404(session, credit_memo_id)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(memo, field, value)
    session.add(memo)
    session.commit()
    session.refresh(memo)
    return _to_response(memo)


@router.post("/{credit_memo_id}/issue", response_model=CreditMemoResponseDto)
def issue_credit_memo(
    credit_memo_id: str, session: Session = Depends(get_session)
) -> CreditMemoResponseDto:
    """Issue a draft credit memo.

    An invoice-linked memo reduces the invoice's balance and refreshes its
    status; the GL post stub is stamped at issue time.
    """
    memo = _get_memo_or_404(session, credit_memo_id)
    if memo.status != CreditMemoStatusEnum.draft:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot issue credit memo in status '{memo.status}'",
        )
    if memo.invoice_id is not None:
        invoice = session.get(Invoice, memo.invoice_id)
        if invoice is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Invoice '{memo.invoice_id}' not found",
            )
        if memo.amount > invoice.balance + BALANCE_EPSILON:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Credit memo exceeds the invoice's remaining balance",
            )
        invoice.balance = round(invoice.balance - memo.amount, 2)
        _recompute_invoice_status(invoice)
    memo.status = CreditMemoStatusEnum.issued
    memo.gl_post_stub = _build_gl_post_stub(memo)
    session.add(memo)
    session.commit()
    session.refresh(memo)
    return _to_response(memo)


@router.post("/{credit_memo_id}/void", response_model=CreditMemoResponseDto)
def void_credit_memo(
    credit_memo_id: str, session: Session = Depends(get_session)
) -> CreditMemoResponseDto:
    """Void an issued credit memo, restoring any balance it reduced."""
    memo = _get_memo_or_404(session, credit_memo_id)
    if memo.status != CreditMemoStatusEnum.issued:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot void credit memo in status '{memo.status}'",
        )
    if memo.invoice_id is not None:
        invoice = session.get(Invoice, memo.invoice_id)
        if invoice is not None and invoice.status != InvoiceStatusEnum.void:
            invoice.balance = round(invoice.balance + memo.amount, 2)
            _recompute_invoice_status(invoice)
    memo.status = CreditMemoStatusEnum.void
    session.add(memo)
    session.commit()
    session.refresh(memo)
    return _to_response(memo)
