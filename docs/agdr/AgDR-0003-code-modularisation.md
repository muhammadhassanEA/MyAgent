---
id: AgDR-0003
timestamp: 2026-05-21T00:00:00Z
agent: claude
model: claude-sonnet-4-6
trigger: tech-design
status: executed
---

# Code modularisation for model selector feature

> In the context of adding model selection to a single-file CLI, facing the choice of where to add the new logic, I decided to extract model-related concerns into a dedicated `models.py` module to achieve separation of concerns, accepting slightly more files for a small project.

## Context

- `src/main.py` currently holds everything: HTTP call, chat loop, Rich UI
- Model selector adds: Ollama `/api/tags` fetch, subscription stub, table rendering, interactive picker, fallback logic
- Adding all of this to `main.py` would push it to ~150+ lines with mixed concerns
- Project is small but expected to grow (OmniSight arch docs reference multi-module design)

## Options Considered

| Option | Pros | Cons |
|--------|------|------|
| Keep single `main.py` | No new files, simple import tree | Mixed concerns, hard to unit-test model logic in isolation |
| Extract `models.py` | Testable in isolation, clean separation, `main.py` stays readable | One extra file |
| Full package split (`models/`, `ui/`, `chat/`) | Maximum modularity | Over-engineering for current size |

## Decision

Chosen: **extract `models.py`** alongside existing `main.py`. `models.py` owns: `list_local_models()`, `check_subscription()`, `select_model()` (interactive picker), and the fallback constant `DEFAULT_MODEL`. `main.py` imports `select_model()` and calls it before the chat loop.

## Consequences

- `src/models.py` is the new home for all model-selection logic
- `src/main.py` shrinks to: import `select_model`, call it, run chat loop
- Unit tests for model fetch + fallback don't need to start the full chat loop
- If a third module is needed later (e.g. `config.py`), the pattern is already established

## Artifacts

- Refs #3
