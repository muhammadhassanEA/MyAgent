import sys
from dataclasses import dataclass, field

import requests
from rich.console import Console
from rich.prompt import Prompt
from rich.table import Table

OLLAMA_TAGS_URL = "http://localhost:11434/api/tags"
DEFAULT_MODEL = "smollm2:135m"
FETCH_TIMEOUT = 3

_MODEL_METADATA: dict[str, dict[str, str]] = {
    "smollm2":       {"context": "8k",    "best_for": "Quick tasks"},
    "llama3.2":      {"context": "128k",  "best_for": "General chat"},
    "llama3.1":      {"context": "128k",  "best_for": "General chat"},
    "llama3":        {"context": "8k",    "best_for": "General chat"},
    "qwen2.5-coder": {"context": "32k",   "best_for": "Coding"},
    "qwen2.5":       {"context": "32k",   "best_for": "General purpose"},
    "qwen3":         {"context": "32k",   "best_for": "General purpose"},
    "mistral":       {"context": "32k",   "best_for": "Instruction following"},
    "deepseek-r1":   {"context": "64k",   "best_for": "Reasoning"},
    "phi4":          {"context": "16k",   "best_for": "Compact reasoning"},
    "phi3":          {"context": "8k",    "best_for": "Compact reasoning"},
    "gemma3":        {"context": "128k",  "best_for": "General chat"},
    "gemma2":        {"context": "8k",    "best_for": "General chat"},
    "nomic-embed":   {"context": "8k",    "best_for": "Embeddings"},
    "mxbai-embed":   {"context": "512",   "best_for": "Embeddings"},
}

_FALLBACK_META = {"context": "—", "best_for": "—"}


class ModelNotFoundError(Exception):
    pass


@dataclass
class Model:
    name: str
    type: str          # "Local" | "Cloud"
    context: str
    best_for: str
    available: bool
    unavail_reason: str = field(default="")


def _lookup_meta(name: str) -> dict[str, str]:
    prefix = name.split(":")[0]
    for key in _MODEL_METADATA:
        if prefix == key or prefix.startswith(key):
            return _MODEL_METADATA[key]
    return _FALLBACK_META


def list_local_models() -> list[Model]:
    resp = requests.get(OLLAMA_TAGS_URL, timeout=FETCH_TIMEOUT)
    resp.raise_for_status()
    tags = resp.json().get("models", [])
    models = []
    for tag in tags:
        name = tag["name"]
        meta = _lookup_meta(name)
        models.append(Model(
            name=name,
            type="Local",
            context=meta["context"],
            best_for=meta["best_for"],
            available=True,
        ))
    return models


def check_subscription() -> list[Model]:
    # Ollama cloud subscription API not yet publicly documented.
    # Returns empty list — Cloud group renders "No active subscription".
    return []


def _render_table(console: Console, local: list[Model], cloud: list[Model], default_name: str) -> None:
    table = Table(title="Available Models", show_lines=False, box=None, padding=(0, 1))
    table.add_column("#",        style="dim",   width=3)
    table.add_column("Name",     style="white", min_width=22)
    table.add_column("Type",     style="dim",   width=6)
    table.add_column("Context",  style="dim",   width=8)
    table.add_column("Best For", style="dim",   min_width=20)
    table.add_column("Status",   width=22)

    for i, m in enumerate(local, start=1):
        label = f"{m.name} [*]" if m.name == default_name else m.name
        table.add_row(
            str(i), label, m.type, m.context, m.best_for,
            "[green]● Available[/green]",
        )

    offset = len(local)
    if cloud:
        for i, m in enumerate(cloud, start=offset + 1):
            if m.available:
                status = "[green]● Available[/green]"
            else:
                reason = f" ({m.unavail_reason})" if m.unavail_reason else ""
                status = f"[yellow]○ Unavailable{reason}[/yellow]"
            table.add_row(str(i), m.name, m.type, m.context, m.best_for, status)
    else:
        table.add_row("", "[dim]No active subscription[/dim]", "Cloud", "—", "—", "[yellow]○ Unavailable[/yellow]")

    console.print(table)
    console.print(f"[dim]\\[*] default[/dim]\n")


def select_model(console: Console) -> str:
    try:
        local = list_local_models()
    except (requests.ConnectionError, requests.Timeout):
        console.print("[red]Error:[/red] Ollama not reachable at localhost:11434. Start Ollama and retry.")
        sys.exit(1)
    except requests.HTTPError as e:
        console.print(f"[red]Error:[/red] Failed to fetch models: {e}")
        sys.exit(1)

    if not local:
        console.print("[red]Error:[/red] No local models found. Run: [bold]ollama pull smollm2:135m[/bold]")
        sys.exit(1)

    try:
        cloud = check_subscription()
    except Exception:
        console.print("[dim]Cloud models unavailable — continuing local-only.[/dim]")
        cloud = []

    if len(local) == 1:
        console.print(f"[dim]Auto-selected only available model: [cyan]{local[0].name}[/cyan][/dim]")
        return local[0].name

    default_name = DEFAULT_MODEL if any(m.name == DEFAULT_MODEL for m in local) else local[0].name
    all_models = local + cloud
    available = [m for m in all_models if m.available]
    default_idx = next((i + 1 for i, m in enumerate(all_models) if m.name == default_name), 1)

    _render_table(console, local, cloud, default_name)

    for attempt in range(2):
        raw = Prompt.ask(
            "Enter number to select",
            default=str(default_idx),
            console=console,
        )
        try:
            choice = int(raw)
            if 1 <= choice <= len(all_models) and all_models[choice - 1].available:
                return all_models[choice - 1].name
        except ValueError:
            pass
        if attempt == 0:
            console.print(f"[yellow]Invalid selection — using default: {default_name}[/yellow]")
        return default_name

    return default_name


def with_fallback(model: str, chat_fn, console: Console):
    try:
        return chat_fn(model)
    except ModelNotFoundError:
        console.print(f"[yellow]Model {model!r} unavailable — falling back to {DEFAULT_MODEL}[/yellow]")
        return chat_fn(DEFAULT_MODEL)
