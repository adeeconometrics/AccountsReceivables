# AR Worktree Demo

Accounts Receivable ERP module demo — a toy project built to showcase **git worktrees**.

## Scope

- Customer master, sales invoices (bills), collections (payments), credit memos,
  and an aging report — built with **FastAPI + SQLModel + fpdf2 + pytest** on `uv`.
- Components and conventions adapted from the TiezAccountingWebApp codebase
  (auth/RBAC excluded; PDF engine deliberately swapped from reportlab to fpdf2).

## Roadmap

- **P0 — Baseline (this commit)**: project scaffold, base models, DTOs, baseline tests.
- **P1 — Core API**: invoice CRUD + document numbering, payments, allocations, credit memos.
- **P2 — Reports**: aging computation + fpdf2 bill/credit-memo/aging renderers.
- **P3 — Frontend**: Jinja + vanilla JS pages, seeded demo data.

See `AGENTS.md` for conventions and commands.
