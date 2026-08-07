"""Typer CLI for the AR module: database seeding for the demo.

Follows the TiezAccountingWebApp ``src/cli.py`` convention of a Typer app
driven through ``uv run python3 -m src.cli``.
"""

from sqlmodel import Session
import typer

from src.db import engine, init_db
from src.mockgen import seed_demo_data

app = typer.Typer()


@app.command()
def seed(
    customer_count: int = typer.Option(
        8, "--customers", "-c", help="Number of customers to create"
    ),
    months_back: int = typer.Option(4, "--months", "-m", help="How far back invoices are dated"),
    seed_value: int = typer.Option(42, "--seed", "-s", help="Deterministic faker/random seed"),
) -> None:
    """Seed the AR demo database with deterministic mock data."""
    init_db()
    with Session(engine) as session:
        counts = seed_demo_data(
            session,
            customer_count=customer_count,
            months_back=months_back,
            seed=seed_value,
        )
    typer.echo(f"Seeded: {counts}")


if __name__ == "__main__":
    app()
