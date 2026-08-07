# Git Worktrees — Cheat Sheet

## Concept

`git worktree add` lets you check out multiple branches of the same repo into
separate directories — all sharing one `.git`. Work on feature branches in
parallel without stashing, switching, or context loss.

## Commands

```sh
git worktree add <path> [-b <branch>] [<commit>]   # new worktree (+ branch)
git worktree list                                   # all worktrees + branch
git worktree remove <path>                          # delete a worktree
git worktree prune                                  # clean stale metadata
git worktree lock <path>                            # prevent removal
```

Common flags: `--detach` (checkout a commit, not a branch), `-f` (force when
dirty). Worktrees are like full clones but share `.git` — no re-clone, no
duplicate history, and a branch can only be checked out in ONE worktree.

## This demo repo

- `main` — stable baseline (scaffold + docs + deck)
- `dev/ar-mvp` — AR MVP integration branch
- Feature worktrees live as siblings: `../worktreedemo-<name>`

```sh
git worktree add ../worktreedemo-backend -b feature/ar-backend
git worktree add ../worktreedemo-frontend -b feature/ar-frontend
git worktree add ../worktreedemo-reports -b feature/ar-reports-fpdf
git worktree add ../worktreedemo-hotfix main     # emergency fix, no new branch
```

## Per-worktree environments

Each worktree runs its own server + SQLite DB:

```sh
AR_DEMO_PORT=8000 DATABASE_URL=sqlite:///ar_demo.sqlite uv run python3 -m src.main   # worktree 1
AR_DEMO_PORT=8001 DATABASE_URL=sqlite:///ar_demo_2.sqlite uv run python3 -m src.main  # worktree 2
```

## Gotchas to demo

- A branch already checked out elsewhere → error "already used by worktree".
- Deleting a worktree dir without `git worktree remove` → stale entry, fixed by `prune`.
- New files are per-worktree until merged (worktrees are independent working trees).
