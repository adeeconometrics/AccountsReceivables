# AR Worktree Demo

Accounts Receivable ERP module demo — a toy project built to showcase **git worktrees**.

## Scope

- Customer master, sales invoices (bills), collections (payments), credit memos,
  and an aging report — built with **FastAPI + SQLModel + fpdf2 + pytest** on `uv`.
- Components and conventions adapted from the TiezAccountingWebApp codebase
  (auth/RBAC excluded; PDF engine deliberately swapped from reportlab to fpdf2).

## Architecture

Component diagram — callgraph-grounded, mapped to `src/` modules:

```mermaid
flowchart TB
    subgraph dev["Entry points"]
        Uvicorn["src/main.py — uvicorn (:8000)"]
        CLI["src/cli.py — typer · seed via src/mockgen.py"]
    end

    subgraph fastapi["FastAPI app — src/app.py · create_app()"]
        Lifespan["lifespan → init_db()"]
        Health["GET /health"]
        Pages["pages router — src/frontend.py · Jinja2 templates"]
        Static["/static — StaticFiles"]
        API["v1 router — /api/v1<br/>customers · invoices · receipts · credit_memos · reports"]
    end

    subgraph core["AR domain core"]
        DTO["src/dto — Pydantic DTOs + validators.py"]
        Models["src/models — SQLModel entities<br/>Customer · Invoice · InvoiceLine · Receipt<br/>ReceiptAllocation · CreditMemo · AuditEntry"]
        Gen["src/generators.py — document numbering"]
        Audit["src/audit.py — record_audit()"]
        Enums["src/dataenum.py — StrEnum statuses"]
        Patches["src/patches.py — Mapped[T] schema fixes"]
    end

    subgraph rep["Reports"]
        Aging["src/reports/aging.py — compute_aging()<br/>buckets · overdue (derived, never persisted)"]
        PDF["src/reports/ — ArPDF on fpdf2<br/>bill.py · credit_memo.py · aging_pdf.py"]
    end

    DB[("SQLite — ar_demo.sqlite<br/>(DATABASE_URL)")]
    Browser["Browser — templates/*.html<br/>+ static/js/*.js"]

    Uvicorn --> API
    CLI --> Models
    Browser --> Pages
    Browser --> Static
    Browser -- "fetch /api/v1/*" --> API
    API --> DTO
    API --> Models
    API --> Gen
    API --> Audit
    API --> Aging
    API --> PDF
    Models --> DB
    Aging --> PDF
```

Document lifecycle (traced through the actual call paths):

```mermaid
sequenceDiagram
    participant JS as Browser JS (api-service.js)
    participant API as /api/v1 routers
    participant DOM as domain (models · generators · audit)
    participant DB as SQLite
    participant REP as reports (aging · fpdf2)

    Note over JS,REP: Invoice → collection → aging
    JS->>API: POST /invoices (draft)
    API->>DOM: validate via DTOs · persist Invoice
    DOM->>DB: insert
    JS->>API: POST /invoices/{id}/issue
    API->>DOM: generate_invoice_number · status ISSUED · gl_post_stub · record_audit
    JS->>API: POST /receipts
    API->>DOM: generate_receipt_number · auto-allocate oldest outstanding<br/>(_find_oldest_outstanding → _apply_allocation)
    API->>DOM: _recompute_invoice_status · record_audit
    JS->>API: GET /reports/aging
    API->>DOM: compute_aging() — derived overdue buckets
    API->>REP: render_aging_pdf() → PDF download
```

Layering notes:

- **Entry points** — `src/main.py` runs the app via uvicorn (`create_app` factory);
  `src/cli.py` seeds deterministic demo data (`--seed 42`) for the worktree showcase.
- **API** — five routers under `/api/v1`; domain logic lives in the handlers
  (issue/void transitions, receipt auto-allocation, GL post stubs via
  `_build_gl_post_stub`).
- **DTOs** — Pydantic request/response schemas are the only boundary between
  routers and clients; `validators.py` holds shared validation.
- **Models** — SQLModel entities with UUID string PKs on shared `BaseModel`;
  `overdue` is computed at query time, never stored.
- **Reports** — `compute_aging()` feeds both the JSON report DTO and the fpdf2
  PDF renderers (deliberate deviation from reportlab in the source system).
- **DB** — SQLite via `DATABASE_URL` (relative to CWD, so each worktree gets
  its own DB file); tables created on startup by `init_db()`.
- **Tests** — `tests/unit` (models, DTOs, generators, aging, PDF) and
  `tests/api` (route suites + pages) mirror this layering 1:1.

## Roadmap

- **P0 — Baseline (this commit)**: project scaffold, base models, DTOs, baseline tests.
- **P1 — Core API**: invoice CRUD + document numbering, payments, allocations, credit memos.
- **P2 — Reports**: aging computation + fpdf2 bill/credit-memo/aging renderers.
- **P3 — Frontend**: Jinja + vanilla JS pages, seeded demo data.

See `AGENTS.md` for conventions and commands.
