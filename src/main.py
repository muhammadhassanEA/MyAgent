import requests
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt

from models import ModelNotFoundError, select_model, with_fallback

OLLAMA_URL = "http://localhost:11434/api/chat"
SYSTEM_PROMPT = (
    "You are a concise assistant. Answer directly and briefly. "
    "No preamble, no filler, no repetition of the question."
)

console = Console()


def _call_ollama(model: str, history: list[dict]) -> str:
    response = requests.post(
        OLLAMA_URL,
        json={"model": model, "messages": history, "stream": False},
        timeout=60,
    )
    if response.status_code == 404:
        raise ModelNotFoundError(model)
    response.raise_for_status()
    data = response.json()
    if "error" in data and "model" in data["error"].lower() and "not found" in data["error"].lower():
        raise ModelNotFoundError(model)
    return data["message"]["content"]


def main() -> None:
    selected_model = select_model(console)
    console.print(Panel(f"[bold]MyAgent[/bold] — model: [cyan]{selected_model}[/cyan]", expand=False))

    history: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
    active_model = selected_model

    while True:
        try:
            user_input = Prompt.ask("[bold green]You[/bold green]")
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Bye.[/dim]")
            break

        if user_input.strip().lower() in {"exit", "quit", "q"}:
            console.print("[dim]Bye.[/dim]")
            break

        history.append({"role": "user", "content": user_input})

        try:
            with console.status("[dim]thinking…[/dim]", spinner="dots"):
                reply = with_fallback(
                    active_model,
                    lambda m: _call_ollama(m, history),
                    console,
                )
        except requests.ConnectionError:
            console.print("[red]Error:[/red] Ollama not reachable at localhost:11434")
            history.pop()
            continue
        except requests.Timeout:
            console.print("[red]Error:[/red] Ollama timed out (>60s)")
            history.pop()
            continue
        except requests.HTTPError as e:
            console.print(f"[red]Error:[/red] {e}")
            history.pop()
            continue

        history.append({"role": "assistant", "content": reply})
        console.print(Panel(Markdown(reply), title="[bold blue]Agent[/bold blue]", expand=False))


if __name__ == "__main__":
    main()
