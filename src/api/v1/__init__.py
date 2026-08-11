"""FastAPI v1 router aggregator for the AR module."""

from fastapi import APIRouter

from src.api.v1 import credit_memos, customers, invoices, receipts, reports

router = APIRouter(prefix="/api/v1")

router.include_router(customers.router)
router.include_router(invoices.router)
router.include_router(receipts.router)
router.include_router(credit_memos.router)
router.include_router(reports.router)
