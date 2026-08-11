# AR Worktree Demo — Plan

Accounts Receivable ERP module demo built to showcase **git worktrees**.
Companion to `GitWorktrees.md` (command cheat sheet for the live demo).

## Toy project: Accounts Receivable (AR) module

Leverages components of the TiezAccountingWebApp (auth/RBAC excluded) into a
fresh minimal FastAPI + SQLModel + **fpdf2** repo. Balances are computed from
AR tables only; GL posting is a documented stub (`gl_post_stub`).

### MVP features

| # | Feature | MVP detail |
|---|---------|-----------|
| F1 | Customer master | CRUD: code, name, TIN, address, contact, credit terms, status (active/closed) |
| F2 | Sales invoice (bill) | Header + line items (description, qty, unit price, amount), GL account per line, monthly-seq doc numbers, status `draft → issued → partially_paid/paid/void` |
| F3 | Collections | Payments with partial allocations to invoices (oldest-first), receipt numbers |
| F4 | Credit memo | Reduces outstanding balance, optional invoice link, own doc sequence |
| F5 | Aging report | Data view: 0–30 / 31–60 / 61–90 / 90+ buckets, per-customer, totals |
| F6 | PDFs (fpdf2) | Bill PDF, Credit Memo PDF, Aging PDF (deliberate deviation from source's reportlab) |

Out of scope: customer portal, dunning, multi-currency, taxes, write-offs.

### User roles (MVP)

| Role | Access & functionality |
|------|------------------------|
| billing_clerk | Create own drafts, issue invoices/credit memos, generate bill/CM PDFs; cannot void/approve |
| collections_officer | Record payments, allocate to invoices, view balances; cannot issue invoices |
| ar_manager | Void approval, full aging view incl. PDF |
| finance_admin | Customer master, doc-number resets, role assignment |
| auditor | Read-only: aging, bills, audit trail |

### Reused components (from TiezAccountingWebApp, non-auth)

- `dataenum` conventions (StrEnum, snake_case) — statuses adapted
- Monthly-reset document number/sequence generators (`src/generators.py` pattern)
- DTO + validator pattern (`src/dto/validators.py` helpers)
- `classify_balance` / aggregation utils (aging buckets)
- PDF base-class patterns (re-rendered on fpdf2 instead of reportlab)
- `/generate-doc-number` route pattern (frontend pre-fetch)
- `mockgen` seeded fake data + CLI seed helpers
- `api-service.js`, `table-utils.js`, `base.html`/`sidebar.html` partials
- Test factory pattern, root `conftest.py` with `TESTING=1`
- `src/patches.py` — Mapped[T] monkey-patches for SQLModel + pydantic

### Phases

| Phase | Scope | Effort |
|-------|-------|--------|
| P0 (done) | Scaffold, base models, DTOs, baseline tests | 0.5 d |
| P1 | Core API: invoice CRUD + numbering, payments + allocations, credit memos, void, audit trail | 1 d |
| P2 | Aging computation + data endpoint; fpdf2 renderers (bill/CM/aging) | 1.5 d |
| P3 | Frontend: customer list, invoice form, collections page, aging view; seeded demo data | 1.5 d |
| P4 | Demo polish: per-worktree envs (ports 8000–8002, per-worktree sqlite), demo script | 0.5 d |

### Branch layout

- `main` — stable baseline (scaffold + this plan + demo deck)
- `dev/ar-mvp` — AR MVP integration branch
- Feature worktrees (siblings, `../worktreedemo-*`): `feature/ar-backend`, `feature/ar-reports-fpdf`, `feature/ar-frontend`, temp `hotfix`

## 10 worktree demo scenarios

1. **Parallel backend/frontend** — one worktree for API/DTOs/tests, one for Jinja/JS; commits land independently, zero stashing.
2. **UI design exploration** — throwaway worktrees (`redesign-*`) for the invoice form; run each, pick one, delete the rest.
3. **Emergency hotfix** — `git worktree add ../hotfix main`, patch, merge; feature worktree untouched.
4. **Isolated code review** — check out a PR branch in a worktree, run it, review without moving off your branch.
5. **Per-worktree demo environments** — each worktree on its own port (8000/8001/8002) with its own sqlite DB.
6. **Risky experiment** — e.g. swap PDF engine or a dep in one worktree; `git worktree remove` if it fails.
7. **Docs in parallel** — docs worktree updates this plan while code worktrees move; no doc-merge conflicts.
8. **Release prep** — release worktree bumps versions/changelog while main keeps moving.
9. **CI fix in isolation** — fix the workflow file in a worktree of main while features continue.
10. **Lifecycle & cleanup** — `git worktree list`, detached-HEAD warning, `prune`, `remove`; `.git` stays small.

## Suggested demo flow (30–40 min)

1. Show `main` baseline + `git worktree list` (single entry).
2. `git worktree add ../worktreedemo-backend -b feature/ar-backend` → implement F1–F2 API.
3. Parallel worktree `feature/ar-frontend` → invoice form; commit to each independently.
4. Mid-demo "prod bug" → hotfix worktree on `main`, merge, show feature worktree untouched.
5. Run all three servers (ports 8000/8001/8002, distinct `DATABASE_URL`) → three feature states live.
6. Merge up, `git worktree list` + `prune`/`remove` cleanup.

## Repo cheat sheet

```sh
git worktree add <path> [-b <branch>] [<commit>]   # new worktree (+ branch)
git worktree list                                   # all worktrees + branch
git worktree remove <path>                          # delete a worktree
git worktree prune                                  # clean stale metadata
```

Create the demo worktrees as siblings:

```sh
git worktree add ../worktreedemo-backend -b feature/ar-backend
git worktree add ../worktreedemo-frontend -b feature/ar-frontend
git worktree add ../worktreedemo-reports -b feature/ar-reports-fpdf
git worktree add ../worktreedemo-hotfix main        # emergency fix, no new branch
```

Per-worktree environments (own port + own SQLite DB):

```sh
AR_DEMO_PORT=8000 DATABASE_URL=sqlite:///ar_demo.sqlite uv run python3 -m src.main
AR_DEMO_PORT=8001 DATABASE_URL=sqlite:///ar_demo_2.sqlite uv run python3 -m src.main
AR_DEMO_PORT=8002 DATABASE_URL=sqlite:///ar_demo_3.sqlite uv run python3 -m src.main
```

Gotchas to demo: a branch already checked out elsewhere errors ("already used by
worktree"); deleting a worktree dir without `git worktree remove` leaves stale
entries fixed by `prune`; new files are per-worktree until merged.

NOTE: `GitWorktrees.md` is the talk draft "Parallelizing Agentic Workflows with
Git Worktrees" — do not overwrite; add repo-specific commands here instead.
