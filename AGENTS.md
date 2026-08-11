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

## Related docs

- `WorktreeDemoPlan.md` — authoritative source for branch layout, MVP scope, and
  worktree demo scenarios; repo cheat sheet lives there, not in `GitWorktrees.md`.
- `GitWorktrees.md` — talk draft, **do not overwrite**.

## Development commands

```sh
uv sync                          # install deps + dev group into .venv
uv run python3 -m src.main       # run API (default port 8000)
uv run pytest tests/             # run tests
uv run pytest tests/unit/test_models.py   # single test file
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
- Unit tests in `tests/unit/`; API tests (`tests/api/`) and test factories
  (`tests/factories/`) are planned, not yet created.
- DB tests use an in-memory SQLite engine (FK enforcement via PRAGMA) from the
  `db_engine`/`db_session` fixtures in `tests/conftest.py`.
- pytest runs with `--strict-markers`; **new markers must be registered** in
  `pyproject.toml` `[tool.pytest.ini_options].markers` (unit/api/slow exist).

## Code conventions enforced by config

- **Ruff**: line-length 100, double quotes, LF line endings. Targets Python 3.12.
- **Prefer `Optional[X]` / `Union[X, Y]`** over `X | None` / `X | Y`
  (UP006/UP007/UP045 explicitly disabled).
- **Imports**: stdlib → third-party → first-party (`src`, `tests`), sorted
  within sections.
- **Max args = 5**, max branches = 12, max locals = 15, max nested blocks = 5.

## Gotcha: `src/patches.py`

Models use `Mapped[T]` annotations, which require the monkey-patches in
`src/patches.py` (unwraps `Mapped[T]` → `T` for Pydantic schema generation and
SQLModel column-type/nullability resolution). `src/models.py` imports it at
module top — any new model file must keep that import or Pydantic schema
generation breaks at class-creation time.

## Domain conventions (AR module)

- Statuses are enums in `src/dataenum.py` (`StrEnum`, snake_case values).
- `overdue` is a **derived** state (computed at query time from `due_date` vs
  balance), never persisted.
- Document numbers (`invoice_number`, `receipt_number`, `credit_memo_number`)
  are unique strings; the monthly-sequence generator lands in phase 1.
- Money is `float` (matching the source system; decimal conversion is out of
  scope for the MVP).
- GL posting is a **stub** for the MVP: balances are computed from AR tables
  only; a `gl_post_stub` field documents the expected DR/CR lines.

## Project structure

- `src/` — app package (`app.py`, `main.py`, `db.py`, `models.py`, `dataenum.py`,
  `generators.py`, `patches.py`, `mockgen.py`, `cli.py`)
- `src/dto/` — Pydantic request/response DTOs + shared validators
- `src/api/v1/` — FastAPI route modules (customers, invoices, receipts,
  credit_memos, reports)
- `src/reports/` — aging computation + fpdf2 PDF generation (bill, credit memo, aging)
- `src/frontend.py` + `src/templates/` + `src/static/` — Jinja2 pages + vanilla JS
- `tests/unit/`, `tests/api/`, `tests/helpers/` — pytest suites
- `demo/` — reveal.js talk deck for the worktree demo (vendored assets)

## Seeding demo data

```sh
uv run python3 -m src.cli --customers 8    # deterministic faker seed (default 42)
```

## Worktree conventions

- Branch layout: `main` is the stable baseline; `dev/ar-mvp` is the current
  integration branch; feature branches live in sibling worktrees
  (`../worktreedemo-<name>`).
- Real env overrides: `DATABASE_URL` (default `sqlite:///ar_demo.sqlite`,
  **relative to CWD**, so each worktree gets its own DB file; `*.sqlite` is
  gitignored) and `DATABASE_ECHO`.
- `AR_DEMO_PORT` is **aspirational** — `src/main.py` hardcodes `port=8000`; the
  env-based port comes in phase P4. Do not rely on it.
