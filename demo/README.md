# Git Worktrees — Reveal.js Deck

Self-contained reveal.js presentation for the talk
*"Parallelizing Agentic Workflows with Git Worktrees"*.
Content follows `../GitWorktrees.md` (talking points only — the document is the script).

## Run

Two options — no build step, no network needed:

```bash
# 1. Just open it (everything is vendored locally)
open index.html

# 2. Or serve it (nice if you open it from other devices)
python3 -m http.server 8000
# then open http://localhost:8000
```

## Structure

| Section | Contents | Slides |
|---|---|---|
| 0 | Title | 1 |
| 1 | Foundations (1.1 mental model · 1.2 mechanism · 1.3 the one rule) | 4 |
| 2 | The developer problem (2.1 stash shuffle · 2.2 branches vs worktrees · 2.3 the answer) | 4 |
| 3 | When to use · how to manage (3.1–3.4) | 5 |
| 4 | Agents (4.1 why · 4.2 harness · 4.3–4.5 scenarios · 4.6 tooling · 4.7 convergence · 4.8 risks) | 9 |
| 5 | When NOT to use (5.1 decision tree · 5.2 costs · 5.3 alternatives) | 4 |
| 6 | Wrap-up (6.1 mental model · 6.2 cheat sheet · 6.3 takeaways · 6.4 sources) | 5 |

32 slides total.

## Navigation

- **Down** — explore the current section (subsection stack). At the end of a
  stack, Down advances to the next section automatically.
- **Left** — next section (the deck is intentionally RTL: sections progress
  leftward). **Right** — previous section.
- `Esc` — overview grid · `F` — fullscreen · `S` — speaker notes (none defined).

## Tech

- reveal.js **5.2.1** (`reveal/dist/`) — vendored locally, no CDN
- **mermaid 10.9** UMD (`vendor/mermaid.min.js`) — diagrams render on slide
  visit, monokai-matched colors
- highlight.js 11 UMD (`vendor/highlight.min.js`) — code highlighting
- Custom **monokai** theme (`css/monokai.css`), accent helpers (`css/deck.css`)

Renders fine from `file://` and over HTTP; diagrams scale to any projector size.
