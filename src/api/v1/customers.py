"""Customer endpoints for the AR module."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from src.dataenum import CustomerStatusEnum
from src.db import get_session
from src.dto.customer_dto import (
    CustomerCreateDto,
    CustomerListResponseDto,
    CustomerResponseDto,
    CustomerUpdateDto,
)
from src.models import Customer

router = APIRouter(prefix="/customers", tags=["customers"])


def _to_response(customer: Customer) -> CustomerResponseDto:
    """Map a customer model to its response DTO."""
    return CustomerResponseDto(
        id=customer.id,
        code=customer.code,
        name=customer.name,
        tin=customer.tin,
        address=customer.address,
        contact_number=customer.contact_number,
        email=customer.email,
        credit_terms_days=customer.credit_terms_days,
        status=customer.status,
        created_at=customer.created_at,
        updated_at=customer.updated_at,
    )


@router.post("", response_model=CustomerResponseDto, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreateDto, session: Session = Depends(get_session)
) -> CustomerResponseDto:
    """Create a customer. Duplicate codes are rejected with 409."""
    customer = Customer(
        code=payload.code,
        name=payload.name,
        tin=payload.tin,
        address=payload.address,
        contact_number=payload.contact_number,
        email=payload.email,
        credit_terms_days=payload.credit_terms_days,
    )
    session.add(customer)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Customer code '{payload.code}' already exists",
        ) from exc
    session.refresh(customer)
    return _to_response(customer)


@router.get("", response_model=CustomerListResponseDto)
def list_customers(
    status_filter: Optional[CustomerStatusEnum] = Query(default=None, alias="status"),
    q: Optional[str] = None,
    session: Session = Depends(get_session),
) -> CustomerListResponseDto:
    """List customers, optionally filtered by status or a name/code search."""
    statement = select(Customer).order_by(Customer.code)
    if status_filter is not None:
        statement = statement.where(Customer.status == status_filter)
    if q:
        pattern = f"%{q}%"
        statement = statement.where(Customer.name.like(pattern) | Customer.code.like(pattern))
    customers = session.exec(statement).all()
    return CustomerListResponseDto(
        customers=[_to_response(customer) for customer in customers],
        count=len(customers),
    )


def _get_customer_or_404(session: Session, customer_id: str) -> Customer:
    """Load a customer by id or raise 404."""
    customer = session.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")
    return customer


@router.get("/{customer_id}", response_model=CustomerResponseDto)
def get_customer(customer_id: str, session: Session = Depends(get_session)) -> CustomerResponseDto:
    """Fetch a single customer."""
    return _to_response(_get_customer_or_404(session, customer_id))


@router.put("/{customer_id}", response_model=CustomerResponseDto)
def update_customer(
    customer_id: str,
    payload: CustomerUpdateDto,
    session: Session = Depends(get_session),
) -> CustomerResponseDto:
    """Update customer fields; only provided fields are applied."""
    customer = _get_customer_or_404(session, customer_id)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(customer, field, value)
    session.add(customer)
    session.commit()
    session.refresh(customer)
    return _to_response(customer)
