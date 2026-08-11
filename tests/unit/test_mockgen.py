"""Tests for the deterministic demo-data seeder."""

from sqlalchemy import create_engine, event
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, select

from src.mockgen import seed_demo_data
from src.models import Customer, Invoice


def _fresh_engine():
    """A fresh in-memory engine mirroring the shared test fixture."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    SQLModel.metadata.create_all(engine)
    return engine


def _snapshot(engine) -> tuple:
    with Session(engine) as session:
        customers = session.exec(select(Customer.code, Customer.name).order_by(Customer.code)).all()
        invoices = session.exec(
            select(Invoice.invoice_number, Invoice.status).order_by(Invoice.invoice_number)
        ).all()
        return customers, invoices


def test_seed_demo_data_is_deterministic() -> None:
    engine_a = _fresh_engine()
    engine_b = _fresh_engine()
    with Session(engine_a) as session:
        counts_a = seed_demo_data(session, customer_count=5, seed=42)
    with Session(engine_b) as session:
        counts_b = seed_demo_data(session, customer_count=5, seed=42)
    assert counts_a == counts_b
    assert _snapshot(engine_a) == _snapshot(engine_b)


def test_seed_demo_data_counts(db_session) -> None:
    counts = seed_demo_data(db_session, customer_count=4, months_back=2, seed=7)
    assert counts["customers"] == 4
    assert counts["invoices"] >= 8
    assert counts["receipts"] >= 1


def test_seed_demo_data_produces_issued_invoices(db_session) -> None:
    seed_demo_data(db_session, customer_count=4, seed=1)
    invoices = db_session.exec(select(Invoice)).all()
    assert invoices
    assert all(invoice.invoice_number for invoice in invoices)
    assert len({invoice.invoice_number for invoice in invoices}) == len(invoices)
