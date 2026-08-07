# Parallelizing Agentic Workflows with Git Worktrees

> **Status: Working draft (v0.1)** — research-backed draft content for the talk *"Parallelizing agentic workflows through git worktrees"*. Written in blog style; meant to be edited, trimmed, and turned into the final narrative (and deck). All facts below are drawn from the sources listed in [§6 Further reading](#6-further-reading); anything marked *(draft note)* is my own scaffolding for you to decide on.

---

## Talk outline — how this document maps to the talk

| # | Talk section | Where it lives in this doc |
|---|---|---|
| 1 | Foundations of worktrees | [§1](#1-foundations-what-a-worktree-actually-is) |
| 2 | The developer problem that motivated worktrees | [§2](#2-the-developer-problem-that-motivated-worktrees) |
| 3 | When to use worktrees + how to manage them | [§3](#3-when-to-use-worktrees--and-how-to-manage-them) |
| 4 | Agents: worktrees as a component of parallel agentic development | [§4](#4-agents--worktrees-as-the-substrate-of-parallel-agentic-development) |
| 5 | When git worktrees are *not* the best | [§5](#5-when-git-worktrees-are-not-the-best) |
| 6 | Wrap-up: mental model, cheat sheet, sources | [§6](#6-wrap-up-mental-model-cheat-sheet-further-reading) |

---

## TL;DR

A **git worktree** lets one repository check out **multiple branches at the same time** into separate directories. The working files are duplicated, but the history, object database, and refs are **shared** — so you get full filesystem isolation without cloning the repo N times.

For a human, worktrees end the "stash → switch → fix → switch → pop" shuffle: you switch contexts by `cd`-ing, not by `git checkout`. For an AI agent, this matters far more: an agent's entire context window is anchored to the files on disk. If the files morph underneath it, the agent "crossfires" with other agents and its context gets polluted. Worktrees give each agent a **physical sandbox** on its own branch — the foundation of conflict-free parallel development.

The thesis of this talk: **worktrees are the filesystem substrate on which parallel agentic workflows are built.** They turn "one repository, one checkout, one developer" into "one repository, many isolated workstreams, many agents," and everything else — task decomposition, project briefs, integration protocols — is orchestration on top of that substrate.

---

# 1. Foundations: what a worktree actually is

## 1.1 The mental model

Until 2015, a git repository had exactly **one working tree**: the directory where your files live, tied to one hidden `.git` directory. If you wanted to work on a different branch, you had to change what was checked out *in that same directory*.

A worktree changes the shape of that model. One repository can have:

- **one main worktree** — the one created by `git init` / `git clone` (the `.git` directory lives here), plus
- **zero or more linked worktrees** — additional directories, each with its own checkout of a different branch, each linked back to the same `.git`.

In git's own words: *"A git repository can support multiple working trees, allowing you to check out more than one branch at a time."*

The analogy that lands in talks: **it's like opening the same Google Doc in two browser tabs** — same underlying history, but Tab A edits the introduction while Tab B edits the conclusion, and both eventually merge back into the same document.

## 1.2 How it works under the hood (the mechanism)

When you run `git worktree add ../project-feat-auth -b feat/auth`, git:

1. Creates a new directory `../project-feat-auth` and checks out branch `feat/auth` into it.
2. Writes a small **`.git` *file*** (not a directory!) in the linked worktree that points at `$GIT_DIR/worktrees/feat-auth` — a private metadata subdirectory inside the main repository's `.git`.
3. That metadata directory holds the **per-worktree state**: the worktree's own `HEAD`, its own **index** (staging area), and a `gitdir` file pointing back to the worktree path.

Everything else — the **object database** (all commits, trees, blobs), **refs** (`refs/heads/*`, `refs/remotes/*`, tags), and the repo **config** — stays in the shared main `.git` and is common to all worktrees.

```mermaid
flowchart LR
    subgraph MainWT["Main worktree — e.g. /project (main)"]
        MainFiles["Working files (branch: main)"]
        MainGit[".git/ directory — the real git data"]
    end

    subgraph LinkA["Linked worktree — e.g. /project-feat-auth (feat/auth)"]
        AFile[".git file → points to .git/worktrees/feat-auth"]
        AFiles["Working files (branch: feat/auth)"]
    end

    subgraph LinkB["Linked worktree — e.g. /project-fix-login (fix/login)"]
        BFile[".git file → points to .git/worktrees/fix-login"]
        BFiles["Working files (branch: fix/login)"]
    end

    subgraph Shared["Shared inside main .git"]
        Objects["Object database (commits, trees, blobs)"]
        Refs["Shared refs (refs/heads/*, refs/remotes/*, tags)"]
        Config["config"]
        MetaA["worktrees/feat-auth/ — HEAD, index, gitdir"]
        MetaB["worktrees/fix-login/ — HEAD, index, gitdir"]
    end

    MainFiles --> MainGit
    MainGit --> Objects
    MainGit --> Refs
    MainGit --> Config
    MainGit --> MetaA
    MainGit --> MetaB
    AFiles --> AFile
    AFile --> MetaA
    BFiles --> BFile
    BFile --> MetaB
```

**Sharing rules at a glance** (from the git-worktree docs):

| Shared across all worktrees | Per-worktree (private) |
|---|---|
| Object database (all history) | `HEAD` |
| Branches, tags, remotes (`refs/`) | The **index** / staging area |
| Repository config | Reflogs |
| Git hooks (global repo-level) | `refs/bisect`, `refs/worktree`, `refs/rewritten` |

The practical consequence: `git commit`, `git log`, `git merge`, `git push` all behave identically inside a linked worktree — you are working against the same repository, just a different snapshot of it.

## 1.3 The one rule that makes it safe

> **A branch can only be checked out in one worktree at a time.**

If you try `git worktree add ../project-auth feat/auth` while `feat/auth` is already checked out in another worktree, git refuses. This is an intentional safety mechanism — it prevents the same branch from diverging across two live directories. (There are two levels of `--force` to bypass it if you *really* know what you're doing, but the docs discourage it.)

## 1.4 A brief history (good for the "why now" beat)

| Version | Date | What landed |
|---|---|---|
| **Git 2.5** | July 29, 2015 | `git worktree add`, `git worktree list`, `git worktree prune` — still marked experimental, with rough submodule edges |
| Git 2.7 | Jan 2016 | `git worktree move`, `git worktree remove` |
| Git 2.15 | Oct 2017 | `git worktree lock`, `git worktree unlock` |
| Git 2.4x+ | 2020s | `git worktree repair`, `--guess-remote`, per-worktree config (`extensions.worktreeConfig`), relative paths — the rough edges smoothed out |

*(draft note: a nice framing here — the feature spent ~10 years as "great if you know it," and then AI coding agents turned it into "core infrastructure." One author literally titled this period "the feature that waited a decade for its moment.")*

---

# 2. The developer problem that motivated worktrees

## 2.1 The stash shuffle (the pre-worktree developer life)

Before worktrees, if you were mid-feature and something urgent landed, your day looked like this — one checkout, one directory, one serialized timeline:

```mermaid
gitGraph
    commit id: "main: v1.2 shipped"
    branch refactor/auth
    checkout refactor/auth
    commit id: "start auth refactor"
    commit id: "half-finished, messy tree"
    checkout main
    branch hotfix/p0
    checkout hotfix/p0
    commit id: "STASH + switch main"
    commit id: "fix P0 bug"
    commit id: "hotfix shipped"
    checkout main
    merge hotfix/p0
    checkout refactor/auth
    commit id: "STASH POP → conflicts"
    commit id: "remember where I was"
    commit id: "finish refactor"
```

Every transition in that graph is a **context switch paid in attention**:

1. `git stash` — your half-finished work is frozen into an opaque blob, and your working memory of it is erased.
2. `git checkout main` → `git checkout -b hotfix/p0` — fix the bug against a *different* codebase state.
3. Ship, then `git checkout refactor/auth` → `git stash pop` — pray the stash applies cleanly (it frequently doesn't when both branches touched the same files).
4. Re-orient: *"What variable was I tracking? Which files were half-migrated?"*

On top of the mental tax, `git checkout` is also a **physical** tax: the working directory's files, build artifacts, and caches are torn down and rebuilt. In a Node/Python/Go repo, that means re-running installs and warmups — *every single time*.

Git's own documentation gives the canonical emergency example: you're mid-refactor, your boss demands an immediate fix, and your working tree is in "such a state of disarray (with new, moved, and removed files…)" that you don't want to risk disturbing any of it. The pre-2.5 answer was stash-and-pray. The post-2.5 answer is a throwaway worktree.

## 2.2 Why branches alone weren't enough

Branches are *pointers* to commit history — cheap, divergent, mergeable. But a repository only ever had **one physical checkout**. A branch and a worktree solve different problems:

- A **branch** answers: *which line of history am I building?*
- A **worktree** answers: *which line of history is physically materialized on my disk right now?*

You could always simulate parallelism with branches, but the single-checkout constraint forced everything into one serialized timeline. The pain points that motivated worktrees, in one list:

- **Context switching cost** — stash/pop, re-orientation, lost momentum.
- **Conflicts on return** — the longer you're away, the more likely `stash pop` or `merge` hits conflicts in files you've since forgotten.
- **No side-by-side** — you can't run the new feature and the hotfix against each other, can't test two dependency versions at once, can't run two dev servers.
- **No code review locally** — to review a colleague's PR branch you had to abandon (or stash) your own work.
- **Build cache invalidation** — every switch nukes `node_modules`-adjacent warm state or forces rebuilds.

## 2.3 The worktree answer — same story, parallel timeline

With one extra directory, the same story becomes two lanes that never disturb each other:

```mermaid
gitGraph
    commit id: "main: v1.2 shipped"
    branch refactor/auth
    checkout refactor/auth
    commit id: "start auth refactor"
    commit id: "refactor commit 1 (messy is OK)"
    checkout main
    branch hotfix/p0
    checkout hotfix/p0
    commit id: "separate worktree: fix P0"
    commit id: "hotfix shipped"
    checkout main
    merge hotfix/p0 id: "main: hotfix lands, refactor untouched"
    checkout refactor/auth
    commit id: "refactor continues, no stash"
    commit id: "refactor done"
    checkout main
    merge refactor/auth id: "main: refactor lands later"
```

Notice what *didn't* happen: no stash, no context reload, no interrupted build, no conflict on return. The refactor lane kept its own files, its own index, its own dev server — the hotfix lane was created, fixed, shipped, and removed **while the refactor directory was never touched**.

**The heuristic that gets quoted a lot:** *if a detour takes longer than about five minutes, or if it's going to happen more than once a week, use a worktree. Stash is fine for a 30-second fix; anything bigger is what worktrees are for.*

---

# 3. When to use worktrees — and how to manage them

## 3.1 When to reach for worktrees (human developer edition)

- **Emergency fixes / hotfix lanes** — the boss-interrupt scenario above. Keep a "production lane" that is always clean, always on `main`-ish, and never touched by feature chaos.
- **Parallel feature development** — two or more features that touch disjoint areas of the codebase, developed in sibling directories.
- **Code review without leaving your desk** — `git worktree add --detach ../review <sha-or-branch>` checks out a colleague's PR into a throwaway worktree. Review, run tests, discard. Your own work never moves.
- **Side-by-side dependency testing** — worktree A on v1 of a library, worktree B on v2; compare behavior before committing to the upgrade. (Each worktree installs its own deps, which for once is a feature: "dependency duplication is a blessing in disguise for dependency testing.")
- **Long-running experiments / spikes** — a throwaway detached worktree (`git worktree add -d`) you can `rm -rf` without touching history.
- **CI-style verification while continuing to develop** — run the full test suite in a clean worktree while your main one stays dirty mid-edit.
- **Keeping a stable "docs/release" lane** — one worktree that only ever contains merge-ready docs or release-prep commits, insulated from in-flight code.

## 3.2 Two layout patterns (pick one and be consistent)

**Pattern A — sibling directories** (recommended; keeps worktrees outside the repo):

```
/projects/
├── my-app/                  ← main worktree (main)
├── my-app-feat-auth/        ← linked worktree (feat/auth)
└── my-app-fix-login/        ← linked worktree (fix/login)
```

**Pattern B — a `trees/` folder inside the repo**:

```
my-app/
├── src/
├── .git/
└── trees/                   ← MUST be in .gitignore
    ├── feat-auth/
    └── fix-login/
```

Pattern B keeps everything in one parent folder (nice for the talk demo), but if you forget the `.gitignore` entry, the main worktree sees every linked worktree as untracked files. A common shell alias kills the friction — create the worktree, then symlink env files in one shot:

```bash
# ~/.zshrc
wt() {
  git worktree add "$1" -b "$2"
  for f in .env .env.local .env.development; do
    [ -f "$f" ] && ln -s "$(pwd)/$f" "$1/$f" && echo "linked $f"
  done
}
```

## 3.3 The lifecycle: create → work → integrate → clean up

### Create

```bash
# New branch in a new worktree (the 90% case)
git worktree add ../my-app-feat-auth -b feat/auth

# Existing branch into a new worktree
git worktree add ../my-app-fix-login fix/login

# Throwaway detached worktree (review / spike)
git worktree add --detach ../my-app-review <sha-or-branch>

# Worktree without checkout (useful for sparse checkout setups)
git worktree add --no-checkout ../my-app-sparse -b feat/sparse
```

Name hygiene matters when agents are involved: use a consistent, greppable pattern (`feat-auth`, `fix-db-perf`, `refactor-types`), because you'll be telling agents (and your future self) which worktree belongs to which task.

### Work

A linked worktree is just a directory — `cd` into it and everything (commits, tests, push) works as usual. Open it as its own project in your editor. Run its own dev server (**on its own port** — see §5).

### Integrate

Once the branch is pushed and merged (see merge strategies below), remove the worktree:

```bash
# git only removes CLEAN worktrees; uncommitted work → --force (and think twice)
git worktree remove ../my-app-feat-auth

# Don't leave the branch behind either
git branch -d feat/auth

# Housekeeping: clear stale metadata for worktrees deleted manually (rm -rf)
git worktree prune
```

### Inspect & repair

```bash
git worktree list                 # main first, then linked; annotations: locked, prunable
git worktree lock  ../archive-2   # pin a worktree (e.g. mounted drives), optionally --reason
git worktree unlock ../archive-2
git worktree move ../old ../new   # relocates metadata properly
git worktree repair               # re-link if the main repo (or a worktree) was moved manually
```

`git worktree list` output looks like:

```text
/projects/my-app                    8f1a2b4 [main]
/projects/my-app-feat-auth          3c9d0e1 [feat/auth]
/projects/my-app-fix-login          d4e5f60 (detached HEAD) prunable
```

## 3.4 Merge strategies for parallel branches

Once parallel branches converge, how you land them matters — especially with agent-produced commits:

| Strategy | Command | When to use |
|---|---|---|
| **Squash merge** | `git merge --squash feat/auth && git commit` | **Default for agent work.** Agents produce exploratory, trial-and-error commit trails; the mainline usually wants one clean "feat: auth" commit. |
| Rebase + fast-forward | `git rebase main` in the worktree, then `git merge feat/auth --ff-only` | When the commits are already clean and meaningful individually; perfectly linear history. |
| Merge commit | `git merge feat/auth` | Larger work units or when branch-level traceability matters; leaves an explicit "integrated here" record. |

*(draft note: the squash-vs-rebase debate is a good audience interaction moment — poll the room, then show the agent-commit-trail case for squash.)*

---

# 4. Agents: worktrees as the substrate of parallel agentic development

## 4.1 Why agents changed the equation

Everything in §2 was about *human* context switching. Agents make the problem **an order of magnitude worse**:

**Sequential delegation is the default — and it's slow.** One agent, one terminal, one branch, one task at a time. You wait for the agent to finish the auth system before it can start on the API layer. The model is fast; the workflow is serialized.

**Running two agents in one checkout is chaos.** When two agents share a directory, they get "crossfighting": Agent A edits a file that Agent B just read; Agent B runs a script that Agent A just deleted. Both lose coherence — and the codebase can be left in a corrupted half-state that neither agent understands.

**Context pollution is the silent killer.** An agent's context window is anchored to the physical files on disk. If you (or another agent, or a branch switch) change the files under a running agent, its next read returns *different code than the code it reasoned about*. Its context is now polluted with functions and variables that don't belong to its task — a guaranteed derailment. Filesystem isolation isn't a nicety for agents; it's the difference between an agent reasoning about a stable world and an agent reasoning about a moving one.

Worktrees give each agent:

- **Its own working directory** (filesystem-level isolation, not just branch-level),
- **Its own branch** (commit freedom, checkpointing),
- **Its own index and git state** (no lock contention on `.git/index`),
- **Shared history and objects** (no N-clone disk blowup, no loss of shared local state).

## 4.2 The harness model

The framing that lands well in a talk: **you are not "using an AI" — you are building a harness.** A harness is the environment you delegate work into: the directories, the branches, the context files, the review loop. `git worktree` is the cheapest, most robust harness primitive we have, because it's plain git — it works with *any* agent tool (Claude Code, opencode, Codex, Gemini CLI, Copilot, custom agents) and requires zero agent-specific infrastructure.

A practical five-pillar system for parallel agentic development:

1. **Isolated setup** — one worktree per agent, no exceptions; consistent naming; per-worktree env files; distinct ports.
2. **Task decomposition before you start** — map *which files each task touches* before creating a single worktree. Overlapping file lists → tasks must be sequential, not parallel. This 10–15 minute planning step saves hours of conflict resolution.
3. **Shared context, not shared state** — every agent reads the same checked-in project brief (`AGENTS.md`): architecture decisions, conventions, API contracts, task list. They share *understanding* but never *write the same files*.
4. **Integration protocol** — decided *before* agents start: PR per agent, or orchestrator-sequenced merges; "branch must pass lint + tests before merge"; lock files are off-limits unless assigned.
5. **Monitoring** — named tmux sessions or log files per agent, `STATUS.md` checkpoints written by each agent, and an orchestrator (human or an agent session) that watches for blockers.

```mermaid
flowchart TB
    O["You / Orchestrator session<br/>Project brief: AGENTS.md, file ownership map, exit criteria"]

    O -->|"task: explore approach A<br/>ownership: src/cache/*"| WA["Worktree A — Agent A<br/>branch: explore/cache-a"]
    O -->|"task: explore approach B<br/>ownership: src/cache/*"| WB["Worktree B — Agent B<br/>branch: explore/cache-b"]
    O -->|"task: payments hotfix<br/>ownership: src/payments/*"| WC["Worktree C — Agent C<br/>branch: fix/payments"]

    WA -->|"commits + tests green"| R["Review + CI per branch"]
    WB -->|"commits + tests green"| R
    WC -->|"commits + tests green"| R

    R -->|"squash-merge winners"| M["main"]
    M -->|"refresh base for next batch"| O
    R -->|"loser branches kept for reference or deleted"| D["archive / discard"]
```

## 4.3 Scenario 1 — Exploring multiple viable solutions in parallel

The highest-leverage agentic pattern: **turn one "which approach?" decision into N parallel experiments.**

You have a problem with several plausible solutions — two libraries, two architectural shapes, two algorithmic strategies. Instead of having one agent try approach A, then tear it down and try approach B, you spawn one agent per approach, each in its own worktree branched from the same baseline:

```mermaid
gitGraph
    commit id: "baseline: shared starting point"
    branch agent-sol-a
    branch agent-sol-b
    branch agent-sol-c
    checkout agent-sol-a
    commit id: "A: spike approach 1"
    commit id: "A: benchmarks + tests"
    checkout agent-sol-b
    commit id: "B: spike approach 2"
    commit id: "B: benchmarks + tests"
    checkout agent-sol-c
    commit id: "C: spike approach 3"
    commit id: "C: fails acceptance"
    checkout main
    merge agent-sol-a id: "winner: squash-merged"
    merge agent-sol-b id: "winner: squash-merged"
    merge agent-sol-c id: "loser: branch kept, not merged"
```

Rules that make this work:

- **Same baseline for everyone.** All agents branch from the same commit (e.g. `worktree.baseRef = "fresh"` semantics in Claude Code, or an explicit `git worktree add -b explore/… <sha>`); otherwise you're comparing apples to oranges.
- **Define the acceptance criteria up front.** "Done" = benchmarks pass, tests pass, demonstrable behavior. Agents without exit criteria either stop too early or keep going past scope.
- **Decide how you'll choose.** You are the judge; the agents are the candidates. Compare branch diffs and evidence, pick the winner, squash-merge it, and keep the losers as branches for reference (or delete them).
- **Watch for duplicated work.** Parallel exploration deliberately trades duplicate effort for wall-clock time — that's the point, but only when the decision is genuinely uncertain.

*(draft note: live-demo candidate — a real decision from your own codebase, e.g. "cache this endpoint two ways and let the agents benchmark against each other.")*

## 4.4 Scenario 2 — Delegating isolated branches to independent workstreams

The "feature factory": decompose a larger effort into **independent tasks with disjoint file ownership**, hand each to an agent in its own worktree, and collect PRs.

```mermaid
flowchart LR
    subgraph Repo["One repository, shared history"]
        M["main"]
        W1["worktree feat/auth — agent 1<br/>owns src/auth/*"]
        W2["worktree feat/api — agent 2<br/>owns src/routes/*"]
        W3["worktree fix/db-perf — agent 3<br/>owns src/db/*"]
        W4["worktree refactor/types — agent 4<br/>owns src/types/*"]
    end
    W1 --> M
    W2 --> M
    W3 --> M
    W4 --> M
```

A worked task table from the playbooks — show this in the talk, it makes the point visually:

| Task | Agent | Primary files | Dependencies | Integration point |
|---|---|---|---|---|
| Auth system | 1 | `src/auth/*` | None | PR after completion |
| API routes | 2 | `src/routes/*` | None | PR after completion |
| DB perf fix | 3 | `src/db/*` | None | PR after completion |
| Frontend forms | 4 | `src/components/forms/*` | Auth system | *After* agent 1 merges |

The critical discipline: **file ownership is a constraint, not a suggestion.** The most expensive mistake in parallel agentic development is launching agents before mapping file ownership — two agents modifying `src/types/index.ts` simultaneously guarantees a merge that costs more than the parallelism saved.

## 4.5 More suggestions for your "when worktrees shine" section

Beyond the two headline scenarios, worktrees-as-agent-sandbox pays off in:

1. **Bug triage / reproduction farm** — each suspected bug gets an agent in a detached worktree: reproduce, bisect, write the failing test. Isolation guarantees one repro doesn't stomp another.
2. **Test & hardening agents** — while the feature agent works, a second agent writes property tests / fuzz cases against the *same feature branch* (or a branch of it) — no waiting.
3. **Dependency-upgrade matrix** — one agent per major version of a dependency (`upgrade/react-18`, `upgrade/react-19`), each running the full test suite in its own worktree; the results table decides the migration.
4. **Refactor + validation pairs** — agent A refactors while agent B independently validates (tests, benchmarks, static analysis) against the refactor's branch — the "reviewer who never read the diff yet."
5. **Documentation / changelog agent** — runs in a parallel worktree, reads the merged code, writes docs — zero risk to in-flight code.
6. **Spike and discard lanes** — cheap, throwaway `--detach` worktrees where an agent can break everything guilt-free and be `rm -rf`'d.
7. **Hotfix lane with agents** — a dedicated, always-clean production worktree that only hotfix agents ever touch; feature agents can't even reach it.
8. **Merge-conflict resolution agent** — a real use case from practice: when the multiverse converges and conflicts appear, spawn a *third* agent in the main directory whose entire task is "read `git status`, resolve the conflicts between feature X and Y."
9. **Benchmark arenas** — two or more agents implementing the same thing with different strategies, then a judge agent (or you) picks by evidence (see Scenario 1).

## 4.6 What the tooling looks like today (2026)

The agent tools have made worktrees first-class. Claude Code is the most explicit:

- `claude --worktree feature-auth` — creates `.claude/worktrees/feature-auth/` on branch `worktree-feature-auth` and starts the session inside it, in one command.
- **Subagent isolation** — a subagent with `isolation: worktree` in its frontmatter automatically runs in its own temporary worktree, removed automatically when done (or swept later if it holds changes). While an agent runs, Claude locks its worktree via `git worktree lock` so concurrent cleanup can't remove it.
- `.worktreeinclude` — a `.gitignore`-syntax file that copies gitignored files (`.env`, secrets) into every new worktree automatically.
- `worktree.baseRef: "fresh"` (default: branch from the remote default branch) vs `"head"` (branch from your current local HEAD — for subagents operating on in-progress work).
- `claude --worktree "#1234"` — branch directly from a GitHub PR.
- **Isolation enforcement** — while in a worktree, Claude blocks tool calls that reach the main checkout: file edits targeting it, commands whose working directory resolves to it, and git redirects (`git -C`, `GIT_DIR`, etc.). The isolation is enforced, not requested.

Other CLIs (opencode, Codex, Gemini CLI) don't all have `--worktree` flags, but they don't need one: **a worktree is just a directory**. `cd` into it and launch any agent there. The pattern is tool-agnostic.

## 4.7 The convergence playbook

After the agents finish, the "maestro" work begins:

1. **Review every branch** — per-worktree PRs, run CI per branch. AI-generated code still gets reviewed.
2. **Choose the merge strategy** (§3.4) — squash for agent trails.
3. **Resolve conflicts deliberately** — with an agent or by hand; this is where upfront file-ownership discipline pays off.
4. **Clean up** — `git worktree remove`, `git branch -d`, `git worktree prune`. A "graveyard of abandoned folders" is the #1 reason people abandon worktree workflows.
5. **Refresh the baseline** — next batch of agents branches from the *new* main, not the stale tip.

## 4.8 Agent-specific risks to name in the talk

- **Context drift** — agents don't share memory. If agent A makes an architectural decision mid-task (a data-model shape change) and doesn't communicate it, agent B builds against the old shape. Mitigation: `AGENTS.md` updates as decisions land; freeze API contracts during parallel runs.
- **Shared lock files** — two agents running `npm install` in *symlinked/shared* `node_modules` can corrupt it. Keep per-worktree installs isolated.
- **Duplicated effort** — parallel exploration buys time at the cost of duplicate work; only parallelize genuinely uncertain decisions.
- **Exit criteria** — without a defined "done," agents under-deliver or over-run. Define "done" in the initial prompt.

---

# 5. When git worktrees are NOT the best

Parallelism isn't free, and worktrees aren't a universal hammer. The honest talk includes the failure modes.

## 5.1 The decision tree

```mermaid
flowchart TD
    Q1{"Do you need multiple branches<br/>materialized at the same time?"}
    Q1 -->|"No"| NO["Stay in one checkout.<br/>A worktree adds disk + env cost for nothing"]
    Q1 -->|"Yes"| Q2{"Do the tasks overlap<br/>the same files — or must land together?"}
    Q2 -->|"Yes"| PLAN["Worktrees still help, but plan hard:<br/>sequence tasks, assign file ownership,<br/>budget for merge conflicts"]
    Q2 -->|"No"| Q3{"Can you pay the per-checkout tax?<br/>(disk, deps, env files, ports, dev servers)"}
    Q3 -->|"Yes"| GO["GO: one worktree per task<br/>+ AGENTS.md + integration protocol"]
    Q3 -->|"No"| ALT["Alternatives:<br/>single checkout + stash,<br/>multiple clones, containers / CI"]
```

## 5.2 The cases against worktrees

**1. Overlapping file ownership.** Worktrees don't make conflicts disappear — they postpone them. Two agents (or two humans) editing `src/types/index.ts` from different worktrees still collide at merge time. If tasks touch the same files, they must be **sequenced, not parallelized**, or given explicit ownership boundaries first. (The #1 failure mode of parallel agentic development is a planning problem, not a tooling problem.)

**2. Tasks that must land as one atomic change.** If work only makes sense merged in a single commit ("the interface change *and* all its callers"), splitting it across worktrees creates merge hell and half-broken intermediates.

**3. Sequential dependencies.** Worktree B that depends on the output of worktree A buys nothing — the parallelism isn't real. Only independent tasks parallelize.

**4. The per-checkout tax (disk + dependencies).** Worktrees share `.git` but **not untracked files**: `node_modules`, Python venvs, build caches, and large binaries are duplicated per worktree. A repo with heavy assets or huge dependency graphs can fill a disk fast. The flip side: this duplication is also the *feature* that enables side-by-side dependency testing (§3.1).

**5. Shared runtime collisions.** Every worktree is a live environment: dev servers, ports, databases, queues. Five worktrees running five dev servers on the same port collide. Plan distinct ports, or run one dev server per "lane" — not one per task.

**6. Env files & secrets sync.** `.env` and friends are untracked, so they don't follow you into a worktree. Options: copy (stale-risk), symlink (update-risk — one agent editing `.env` affects all), or tooling like `.worktreeinclude`. This is real operational overhead — and a security surface to mention.

**7. Submodules.** Git's own docs: *"support for submodules is incomplete… It is NOT recommended to make multiple checkouts of a superproject."* Submodule-heavy repos are the classic exception.

**8. Worktree sprawl.** No hard technical limit, but each worktree adds mental overhead: "which folder was which task?" Past ~5–10 concurrent worktrees, the monitoring cost overtakes the parallelism gains — and graveyards of abandoned worktrees are how the workflow dies.

**9. Tiny tasks.** Stash is fine for a 30-second fix. Worktrees are a lifecycle investment — create, work, merge, remove — that only pays off past the "five-minute rule."

**10. Single-active-branch workflows.** GitFlow-style long-lived branches, or a team that genuinely only ever has one thing in flight: worktrees add cost with zero benefit.

**11. Nested or misplaced worktrees.** Don't nest worktrees inside worktrees; if you move things manually, run `git worktree repair` or the links break silently.

## 5.3 When alternatives beat worktrees

| Alternative | When it wins |
|---|---|
| **Single checkout + stash** | Quick detours (<5 min), rare interruptions |
| **Multiple clones** | When you need *fully independent* repos: separate remotes, credentials, or `.git` state per workstream. Cost: no shared objects, no shared local history |
| **Containers / VMs / ephemeral CI runners** | When isolation must extend beyond the filesystem — separate OS, network, databases. (CI pipelines already run in ephemeral containers; worktrees are a *local* workflow optimization, not a CI replacement) |
| **In-session subagents** | For parallelism within a single bounded context, agent frameworks' native subagents may suffice — worktrees shine for large, genuinely independent tasks |

The honest summary: **worktrees are the right tool when the parallelism is real (independent tasks, uncertain decisions) and the environment tax is affordable. They are the wrong tool when the "parallel" tasks secretly share files, state, or resources.**

---

# 6. Wrap-up: mental model, cheat sheet, further reading

## 6.1 The mental model for the talk

> **Switch contexts by `cd`, not by `checkout`.**
> A worktree is a cheap, disposable context. For humans it ends the stash shuffle; for agents it is the difference between a stable world and a moving one. Everything else — decomposition, briefs, merge protocols — is orchestration on top of the filesystem substrate git gives you.

## 6.2 Command cheat sheet

| Goal | Command |
|---|---|
| New worktree + branch | `git worktree add ../app-feat -b feat/xyz` |
| Existing branch, new worktree | `git worktree add ../app-fix fix/xyz` |
| Throwaway detached worktree | `git worktree add --detach ../app-review <ref>` |
| List all worktrees | `git worktree list` |
| Remove a clean worktree | `git worktree remove ../app-feat` |
| Remove unclean / locked worktree | `git worktree remove -f ../app-feat` (twice `-f` if locked) |
| Pin / unpin a worktree | `git worktree lock ../app-archive --reason "…"` / `unlock` |
| Relocate a worktree | `git worktree move ../old ../new` |
| Housekeeping after manual deletes | `git worktree prune` |
| Re-link after moving the repo | `git worktree repair` |

## 6.3 Key takeaways (candidate closing slide)

1. Worktrees = multiple checkouts of one repo: isolated files, shared history.
2. They solved a real human problem (context switching, stash shuffle) — and then agents made them essential.
3. For agentic development: one worktree per agent = filesystem-level isolation, no crossfighting, no context pollution.
4. Use them for parallel solution exploration and independent workstream delegation; sequence anything that overlaps files.
5. Know the tax (disk, deps, env, ports) — and clean up when you're done.

## 6.4 Further reading

- Git documentation — `git-worktree`: https://git-scm.com/docs/git-worktree
- Claude Code docs — "Run parallel sessions with worktrees": https://code.claude.com/docs/en/worktrees
- W. Spurlock — "The Ultimate Guide to Git Worktrees: Supercharging AI Agents & Parallel Development" (2026): https://williamspurlock.com/blog/git-worktrees-ai-agents/
- K. B. Jung — "Using git worktree for parallel AI agent development" (2026): https://sonim1.com/en/blog/git-worktree-for-parallel-ai-agents/
- MindStudio — "Parallel Agentic Development With Git Worktrees: A Practical Playbook" (2026): https://www.mindstudio.ai/blog/parallel-agentic-development-git-worktrees

## 6.5 Open items for this draft

*(draft note: decide before the talk)*

- [ ] Pick a live-demo candidate: parallel solution exploration (Scenario 1) is the most visual.
- [ ] Verify all mermaid diagrams render on the platform you'll present from (gitGraph support varies).
- [ ] Trim §3 (command reference) to slides if the talk is time-boxed — it's written as a blog appendix.
- [ ] Add a real-world war story (yours or a cited one) to §4.3/§4.4.
- [ ] Decide stance on the agent-tool specifics (§4.6) — current as of mid-2026; re-check before the talk.
