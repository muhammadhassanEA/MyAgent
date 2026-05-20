---
id: AgDR-0001
timestamp: 2026-05-20T08:35:00Z
agent: claude
model: claude-sonnet-4-6
trigger: user-prompt
status: executed
---

# HTTP client library choice — requests

> In the context of a synchronous rich CLI tool calling a local Ollama HTTP API, facing the choice of HTTP client, I decided to use `requests` to achieve simple, readable API calls, accepting that it is sync-only and has no HTTP/2 support.

## Context

- Single endpoint: `POST http://localhost:11434/api/chat`
- CLI is fully synchronous — no async event loop, no concurrency needed
- Fresh project with minimal existing dependencies
- Ollama Python SDK exists but adds an abstraction layer we don't need

## Options Considered

| Option | Pros | Cons |
|--------|------|------|
| `requests` | Battle-tested, minimal API, sync-friendly, universally known | Sync-only, no HTTP/2 |
| `httpx` | Async + sync, HTTP/2, modern typing | Heavier, async unused in this context |
| Ollama Python SDK | Purpose-built, typed response models | Extra abstraction, tied to Ollama SDK release cycle |
| `urllib` (stdlib) | Zero additional dependency | Verbose, no JSON helpers, harder to maintain |

## Decision

Chosen: **`requests`**, because the caller is a synchronous CLI loop with no concurrency requirements. The single Ollama endpoint is a plain JSON POST — `requests` handles it in two lines. Adding `httpx` or the Ollama SDK would introduce unused capabilities and a larger dependency surface for no gain at this project stage.

## Consequences

- `requests` is pinned at `>=2.33.1` in `pyproject.toml`
- If the project later needs async streaming responses from Ollama, replace with `httpx` and update this AgDR
- `requests.Timeout` must be caught explicitly (not done in v1 — tracked as a follow-up)

## Artifacts

- PR: https://github.com/muhammadhassanEA/MyAgent/pull/2
- Refs #1
