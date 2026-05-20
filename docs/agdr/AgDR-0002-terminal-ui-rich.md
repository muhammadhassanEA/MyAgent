---
id: AgDR-0002
timestamp: 2026-05-20T08:38:00Z
agent: claude
model: claude-sonnet-4-6
trigger: user-prompt
status: executed
---

# Terminal UI library choice — rich

> In the context of a rich CLI chat tool displaying model responses in a terminal, facing the choice of terminal UI library, I decided to use `rich` to achieve polished output with spinners and markdown rendering, accepting a larger dependency footprint than plain print.

## Context

- Interactive chat loop: user types, model responds
- Responses may contain markdown (code blocks, lists) from the LLM
- User needs visual feedback during inference wait (spinner)
- Visual separation between user input and agent output is important for readability
- Project has no existing UI library

## Options Considered

| Option | Pros | Cons |
|--------|------|------|
| `rich` | Panels, markdown rendering, spinners, colour, minimal code | ~1 MB install, more than bare minimum |
| `click` / `typer` | Styled CLI args, good for commands | Not designed for interactive REPL loops; no markdown or spinners |
| `curses` / `urwid` | Full-featured TUI widgets | Complex API, significant boilerplate, overkill for simple chat |
| `print` (stdlib) | Zero deps | No spinner, no markdown, no visual structure — poor UX |

## Decision

Chosen: **`rich`**, because the three specific needs — spinner during inference, markdown rendering of LLM output, and panel-based visual separation — are each one line with `rich` and would each require non-trivial custom code otherwise. The combined value outweighs the size cost for a developer tool.

## Consequences

- `rich>=15.0.0` pinned in `pyproject.toml`
- `Markdown`, `Panel`, `Prompt`, `Console`, and `console.status` are the only features used — a lightweight subset
- If the project moves to a web UI or API-only mode, `rich` can be removed entirely without touching business logic

## Artifacts

- PR: https://github.com/muhammadhassanEA/MyAgent/pull/2
- Refs #1
