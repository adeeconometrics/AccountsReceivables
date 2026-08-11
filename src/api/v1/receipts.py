"""Receipt (collection) endpoints for the AR module."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from src.dataenum import InvoiceStatusEnum
from src.db import get_session
from src.dto.receipt_dto import (
    ReceiptAllocationResponseDto,
    ReceiptCreateDto,
    ReceiptListResponseDto,
    ReceiptResponseDto,
)
from src.generators import generate_receipt_number
from src.models import Customer, Invoice, Receipt, ReceiptAllocation

router = APIRouter(prefix="/receipts", tags=["receipts"])

BALANCE_EPSILON = 0.005


def _to_allocation_response(allocation: ReceiptAllocation) -> ReceiptAllocationResponseDto:
    """Map a receipt allocation to its response DTO."""
    return ReceiptAllocationResponseDto(
        id=allocation.id,
        invoice_id=allocation.invoice_id,
        amount=allocation.amount,
    )


def _to_response(receipt: Receipt) -> ReceiptResponseDto:
    """Map a receipt model to its response DTO."""
    allocated = sum(allocation.amount for allocation in receipt.allocations)
    return ReceiptResponseDto(
        id=receipt.id,
        receipt_number=receipt.receipt_number,
        customer_id=receipt.customer_id,
        payment_date=receipt.payment_date,
        amount=receipt.amount,
        unallocated_amount=round(receipt.amount - allocated, 2),
        remarks=receipt.remarks,
        gl_post_stub=receipt.gl_post_stub,
        allocations=[_to_allocation_response(allocation) for allocation in receipt.allocations],
        created_at=receipt.created_at,
        updated_at=receipt.updated_at,
    )


def _recompute_invoice_status(invoice: Invoice) -> None:
    """Derive an invoice's status from its remaining balance."""
    if invoice.balance <= BALANCE_EPSILON:
        invoice.status = InvoiceStatusEnum.paid
    else:
        invoice.status = InvoiceStatusEnum.partially_paid


def _apply_allocation(invoice: Invoice, amount: float) -> None:
    """Apply a payment amount to an invoice's balance and refresh its status."""
    invoice.balance = round(invoice.balance - amount, 2)
    _recompute_invoice_status(invoice)


def _find_oldest_outstanding(session: Session, customer_id: str) -> list[Invoice]:
    """Return a customer's outstanding invoices, oldest due date first."""
    statement = (
        select(Invoice)
        .where(
            Invoice.customer_id == customer_id,
            Invoice.status.in_([InvoiceStatusEnum.issued, InvoiceStatusEnum.partially_paid]),
            Invoice.balance > BALANCE_EPSILON,
        )
        .order_by(Invoice.due_date.asc())
    )
    return list(session.exec(statement).all())


def _auto_allocate(
    session: Session, customer_id: str, amount: float
) -> list[tuple[Invoice, float]]:
    """Allocate a payment to the customer's oldest outstanding invoices first."""
    allocations: list[tuple[Invoice, float]] = []
    remaining = amount
    for invoice in _find_oldest_outstanding(session, customer_id):
        if remaining <= BALANCE_EPSILON:
            break
        applied = min(invoice.balance, remaining)
        allocations.append((invoice, applied))
        remaining = round(remaining - applied, 2)
    return allocations


def _build_gl_post_stub(amount: float) -> str:
    """Return the expected DR/CR lines for recording a receipt (GL is stubbed)."""
    return f"DR 1100 Cash {amount:.2f} | CR 1200 AR {amount:.2f}"


@router.post("", response_model=ReceiptResponseDto, status_code=status.HTTP_201_CREATED)
def create_receipt(
    payload: ReceiptCreateDto, session: Session = Depends(get_session)
) -> ReceiptResponseDto:
    """Record a payment.

    Allocations are optional: when omitted, the payment is applied to the
    customer's oldest outstanding invoices first. Allocated amounts must not
    exceed the receipt amount or any invoice's balance.
    """
    customer = session.get(Customer, payload.customer_id)
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer '{payload.customer_id}' not found",
        )

    planned: list[tuple[Invoice, float]] = []
    if payload.allocations:
        total_allocated = 0.0
        for allocation_payload in payload.allocations:
            invoice = session.get(Invoice, allocation_payload.invoice_id)
            if invoice is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Invoice '{allocation_payload.invoice_id}' not found",
                )
            if invoice.customer_id != payload.customer_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Allocation invoice does not belong to the receipt customer",
                )
            if invoice.status not in (
                InvoiceStatusEnum.issued,
                InvoiceStatusEnum.partially_paid,
            ):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Cannot allocate to invoice in status '{invoice.status}'",
                )
            if allocation_payload.amount > invoice.balance + BALANCE_EPSILON:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Allocation exceeds the invoice's remaining balance",
                )
            total_allocated += allocation_payload.amount
            planned.append((invoice, allocation_payload.amount))
        if total_allocated > payload.amount + BALANCE_EPSILON:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Allocations exceed the receipt amount",
            )
    else:
        planned = _auto_allocate(session, payload.customer_id, payload.amount)

    receipt = Receipt(
        receipt_number=generate_receipt_number(session, payload.payment_date),
        customer_id=payload.customer_id,
        payment_date=payload.payment_date,
        amount=payload.amount,
        remarks=payload.remarks,
        gl_post_stub=_build_gl_post_stub(payload.amount),
    )
    for invoice, applied in planned:
        allocation = ReceiptAllocation(invoice=invoice, amount=applied)
        receipt.allocations.append(allocation)
        _apply_allocation(invoice, applied)

    session.add(receipt)
    session.commit()
    session.refresh(receipt)
    return _to_response(receipt)


@router.get("", response_model=ReceiptListResponseDto)
def list_receipts(
    customer_id: Optional[str] = None,
    session: Session = Depends(get_session),
) -> ReceiptListResponseDto:
    """List receipts, optionally filtered by customer."""
    statement = select(Receipt).order_by(Receipt.payment_date.desc())
    if customer_id is not None:
        statement = statement.where(Receipt.customer_id == customer_id)
    receipts = session.exec(statement).all()
    return ReceiptListResponseDto(
        receipts=[_to_response(receipt) for receipt in receipts],
        count=len(receipts),
    )


def _get_receipt_or_404(session: Session, receipt_id: str) -> Receipt:
    """Load a receipt by id or raise 404."""
    receipt = session.get(Receipt, receipt_id)
    if receipt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Receipt not found")
    return receipt


@router.get("/{receipt_id}", response_model=ReceiptResponseDto)
def get_receipt(receipt_id: str, session: Session = Depends(get_session)) -> ReceiptResponseDto:
    """Fetch a single receipt."""
    return _to_response(_get_receipt_or_404(session, receipt_id))
