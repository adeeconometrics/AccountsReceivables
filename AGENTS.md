# AR Worktree Demo — AGENTS.md

Accounts Receivable ERP module demo, built as a showcase for **git worktrees**.
The scaffold follows the conventions set by the TiezAccountingWebApp repository
(auth/RBAC excluded); domain components are adapted from that codebase.

## Stack

- **FastAPI** (`src/app.py`) serves the JSON API; `create_app()` factory with
  lifespan-managed `init_db()`.
- **SQLModel** ORM (`src/models.py`) on SQLite — UUID string PKs, snake_case
  table names, `created_at`/`updated_at` on a shared `BaseModel`.
- **fpdf2** (`fpdf`) for PDF generation (bills, credit memos, aging) — a
  deliberate deviation from the source system's reportlab.
- **pytest** for tests; everything runs through `uv` (Astral — not pip, not poetry).

## Development commands

```sh
uv sync                          # install deps + dev group into .venv
uv run python3 -m src.main       # run API (default port 8000)
uv run pytest tests/             # run tests
uv run ruff check .              # lint
uv run ruff format .             # format
```

## Verification order (matches CI intent)

```sh
uv run ruff check . --statistics
uv run ruff format --check .
uv run pytest tests/ --cov=src --cov-report=term-missing
```

### Test details

- Root `conftest.py` sets `TESTING=1` before any src imports — keep it at the
  project root.
- Unit tests in `tests/unit/`, API integration tests in `tests/api/` (later
  phases), test factories in `tests/factories/`.
- DB tests use an in-memory SQLite engine from the `db_engine`/`db_session`
  fixtures in `tests/conftest.py`.

## Code conventions enforced by config

- **Ruff**: line-length 100, double quotes, LF line endings. Targets Python 3.12.
- **Prefer `Optional[X]` / `Union[X, Y]`** over `X | None` / `X | Y`
  (UP006/UP007/UP045 explicitly disabled).
- **Imports**: stdlib → third-party → first-party (`src`, `tests`), sorted
  within sections.
- **Max args = 5**, max branches = 12, max locals = 15, max nested blocks = 5.

## Domain conventions (AR module)

- Statuses are enums in `src/dataenum.py` (`StrEnum`, snake_case values).
- `overdue` is a **derived** state (computed at query time from `due_date` vs
  balance), never persisted.
- Document numbers (`invoice_number`, `receipt_number`, `credit_memo_number`)
  are unique strings; the monthly-sequence generator lands in phase 2.
- Money is `float` (matching the source system; decimal conversion is out of
  scope for the MVP).
- GL posting is a **stub** for the MVP: balances are computed from AR tables
  only; a `gl_post_stub` field documents the expected DR/CR lines.

## Project structure

- `src/` — app package (`app.py`, `main.py`, `db.py`, `models.py`, `dataenum.py`)
- `src/dto/` — Pydantic request/response DTOs + shared validators
- `src/api/v1/` — FastAPI route modules (phase 2)
- `src/reports/` — fpdf2 PDF generation (phase 3)
- `tests/` — unit and (later) API tests

## Worktree conventions

- `main` is the baseline; feature branches live in sibling worktrees
  (`../worktreedemo-<name>`), each running on its own port with its own SQLite
  DB (e.g. `AR_DEMO_PORT` / `DATABASE_URL` env overrides).
