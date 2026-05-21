---
id: AgDR-0004
timestamp: 2026-05-21T00:00:00Z
agent: claude
model: claude-sonnet-4-6
trigger: tech-design
status: executed
---

# Model selection UX — Rich table + numbered prompt

> In the context of a CLI model picker with no new dependency budget, facing the choice of how to render the model list and capture user selection, I decided to use Rich Table + Rich Prompt (numbered input) to achieve a clear visual display with zero new dependencies, accepting that it is not arrow-key navigable.

## Context

- AgDR-0002 committed to `rich` as the only UI library — no new deps
- Need to display models grouped by type (Local / Cloud) with colour status indicators
- User must be able to select a model or confirm a pre-selected default
- Arrow-key navigation requires `curses`, `prompt_toolkit`, or `questionary` — all outside the no-new-deps constraint

## Options Considered

| Option | Pros | Cons |
|--------|------|------|
| Rich Table + `Prompt.ask` (numbered) | No new deps, readable, colour-coded, Rich already present | No arrow-key nav |
| `questionary` interactive list | Arrow-key nav, polished | New dependency |
| `prompt_toolkit` | Fully featured TUI input | Heavy, new dependency |
| Plain `input()` + printed list | Zero deps | No colour, no table structure |

## Decision

Chosen: **Rich Table + `Prompt.ask` with numbered input**. Render a Rich Table with `Local` / `Cloud` sections, colour status dots (green `●` for available, orange `○` for unavailable), then prompt `Enter number [default: 1]:`. Single Enter confirms the default. This covers all ACs with no new runtime dependencies.

## Consequences

- Model table uses `rich.table.Table` with columns: `#`, `Name`, `Type`, `Context`, `Best For`, `Status`
- Colour applied via Rich markup: `[green]●[/green]` / `[yellow]○[/yellow]`
- `Prompt.ask` with `default="1"` handles Enter-to-confirm
- No arrow-key navigation in v1 — acceptable per ticket out-of-scope (no complex UI)
- If arrow-key nav is later requested, replace `Prompt.ask` with `questionary.select` and add the dep

## Artifacts

- Refs #3
