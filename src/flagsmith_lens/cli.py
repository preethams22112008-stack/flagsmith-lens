from __future__ import annotations
import asyncio
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from flagsmith_lens.client import FlagsmithClient
from flagsmith_lens.config import load_config, save_config, LensConfig
from flagsmith_lens.codegen.generator import (
    generate_typescript_definitions,
    generate_python_definitions,
    write_codegen_file,
)
from flagsmith_lens.scanner.auditor import CodebaseAuditor
from flagsmith_lens.docker.compose_gen import generate_docker_setup
from flagsmith_lens.tui.app import FlagsmithLensTUI

app = typer.Typer(
    name="lens",
    help="Flagsmith Lens — The Ultimate Developer Toolbelt and Terminal UI for Self-Hosted Flagsmith",
    no_args_is_help=True,
)
docker_app = typer.Typer(name="docker", help="Manage self-hosted Flagsmith & Edge Proxy Docker stacks")
app.add_typer(docker_app)

console = Console()


@app.command()
def tui(
    dir: Optional[str] = typer.Option(None, "--dir", "-d", help="Root directory of the project to scan/audit"),
) -> None:
    """Launch the interactive Terminal User Interface (TUI) dashboard."""
    target_path = Path(dir).resolve() if dir else Path.cwd()
    tui_app = FlagsmithLensTUI(root_dir=target_path)
    tui_app.run()


@app.command()
def list(
    env: str = typer.Option("Development", "--env", "-e", help="Environment to query (Development, Staging, Production)"),
) -> None:
    """List all feature flags in an environment."""
    client = FlagsmithClient()
    flags = asyncio.run(client.get_flags(env))

    table = Table(title=f"🚩 Flagsmith Flags — Environment: [bold cyan]{env}[/bold cyan]")
    table.add_column("Status", justify="center")
    table.add_column("Flag Key", style="bold white", no_wrap=True)
    table.add_column("Type", style="cyan")
    table.add_column("Value")
    table.add_column("Tags", style="dim")
    table.add_column("Description", style="dim")

    for f in flags:
        status = "[bold green]● ON[/bold green]" if f.enabled else "[dim red]○ OFF[/dim red]"
        val_str = str(f.value) if f.value is not None else "-"
        tags_str = ", ".join(f.tags) if f.tags else "-"
        table.add_row(status, f.name, f.type.value, val_str, tags_str, f.description or "-")

    console.print(table)


@app.command()
def toggle(
    flag_key: str = typer.Argument(..., help="Name of the feature flag to toggle"),
    env: str = typer.Option("Development", "--env", "-e", help="Environment (Development, Staging, Production)"),
) -> None:
    """Toggle a feature flag's state (ON/OFF)."""
    client = FlagsmithClient()
    updated = asyncio.run(client.toggle_flag(env, flag_key))

    if updated:
        status_str = "[bold green]ON[/bold green]" if updated.enabled else "[dim red]OFF[/dim red]"
        console.print(f"✨ Feature flag [bold white]{flag_key}[/bold white] is now {status_str} in [cyan]{env}[/cyan]!")
    else:
        console.print(f"[bold red]Error:[/bold red] Flag '{flag_key}' not found in {env}.")


@app.command()
def codegen(
    lang: str = typer.Option("ts", "--lang", "-l", help="Language target: 'ts' (TypeScript) or 'python'"),
    out: Optional[str] = typer.Option(None, "--out", "-o", help="Output file path"),
    env: str = typer.Option("Development", "--env", "-e", help="Environment schema to extract"),
) -> None:
    """Generate type-safe definitions from Flagsmith flags (prevents typo bugs)."""
    client = FlagsmithClient()
    flags = asyncio.run(client.get_flags(env))

    if lang.lower() in ["ts", "typescript"]:
        content = generate_typescript_definitions(flags)
        default_out = Path.cwd() / "types" / "flags.d.ts"
    elif lang.lower() in ["py", "python"]:
        content = generate_python_definitions(flags)
        default_out = Path.cwd() / "flags.py"
    else:
        console.print(f"[bold red]Unsupported language:[/bold red] {lang}. Use 'ts' or 'python'.")
        raise typer.Exit(1)

    target_file = Path(out).resolve() if out else default_out
    write_codegen_file(content, target_file)

    console.print(
        Panel.fit(
            f"✅ [bold green]Type Generation Complete![/bold green]\n"
            f"Target: [cyan]{target_file}[/cyan]\n"
            f"Typed Flags: [bold white]{len(flags)}[/bold white] flags strongly typed\n"
            f"Language: [bold magenta]{lang.upper()}[/bold magenta]",
            title="Flagsmith Lens CodeGen",
            border_style="green",
        )
    )


@app.command()
def audit(
    dir: Optional[str] = typer.Option(None, "--dir", "-d", help="Directory to scan for codebase flag calls"),
    env: str = typer.Option("Development", "--env", "-e", help="Environment to compare against"),
) -> None:
    """Audit codebase for Ghost Flags (missing in Flagsmith) and Dead Flags (technical debt)."""
    scan_dir = Path(dir).resolve() if dir else Path.cwd()
    client = FlagsmithClient()
    flags = asyncio.run(client.get_flags(env))

    with console.status(f"[cyan]Scanning codebase AST in [bold]{scan_dir}[/bold]...[/cyan]"):
        auditor = CodebaseAuditor(scan_dir)
        issues = auditor.scan(flags)

    if not issues:
        console.print(
            Panel.fit(
                "✨ [bold green]Clean Codebase! Zero Drift Detected.[/bold green]\n"
                "All feature flags called in code strictly match active Flagsmith definitions.",
                title="Flagsmith Lens Audit",
                border_style="green",
            )
        )
        return

    table = Table(title=f"🔍 Codebase Drift & Dead Flag Audit ({len(issues)} findings)")
    table.add_column("Severity", justify="center")
    table.add_column("Flag Key", style="bold white")
    table.add_column("Location", style="cyan")
    table.add_column("Diagnosis & Recommendation")

    for iss in issues:
        sev_badge = "[bold red]ERROR[/bold red]" if iss.severity.value == "ERROR" else "[bold yellow]WARN[/bold yellow]"
        table.add_row(
            sev_badge,
            iss.flag_key,
            f"{iss.file_path}:{iss.line_number}",
            f"{iss.message}\n[dim]💡 {iss.suggestion}[/dim]",
        )

    console.print(table)


@app.command()
def status() -> None:
    """Check connectivity and latency to Flagsmith Core API and Rust Edge Proxy."""
    client = FlagsmithClient()
    with console.status("[cyan]Probing Flagsmith infrastructure...[/cyan]"):
        is_live, msg, core_lat = asyncio.run(client.check_connection())
        edge_lat = asyncio.run(client.check_edge_proxy())

    core_status = f"[bold green]LIVE[/bold green] ({core_lat:.1f}ms)" if is_live else f"[bold yellow]OFFLINE[/bold yellow] (Local Engine active)"
    edge_status = f"[bold green]ONLINE[/bold green] ({edge_lat:.2f}ms)" if edge_lat is not None else "[dim]Not Detected[/dim]"

    console.print(
        Panel.fit(
            f"• Flagsmith Core API:  {core_status}\n"
            f"• Rust Edge Proxy:     {edge_status}\n"
            f"• API Endpoint:        [cyan]{client.config.api_url}[/cyan]\n"
            f"• Edge Proxy Endpoint: [cyan]{client.config.edge_proxy_url or 'Disabled'}[/cyan]",
            title="Flagsmith Lens Infrastructure Status",
            border_style="cyan",
        )
    )


@app.command()
def init(
    api_url: str = typer.Option("http://localhost:8000/api/v1", "--api-url", help="Flagsmith Core API URL"),
    edge_url: str = typer.Option("http://localhost:8001/api/v1", "--edge-url", help="Rust Edge Proxy URL"),
    docker: bool = typer.Option(False, "--docker", help="Also generate Docker Compose files for self-hosting"),
) -> None:
    """Initialize a flagsmith-lens configuration in the current workspace."""
    cfg = LensConfig(api_url=api_url, edge_proxy_url=edge_url)
    save_config(cfg)
    console.print("✅ Created [bold cyan]lens.config.json[/bold cyan]!")

    if docker:
        files = generate_docker_setup(Path.cwd())
        console.print("🐳 [bold green]Self-hosted Docker stack initialized:[/bold green]")
        for k, v in files.items():
            console.print(f"  • {k}: [cyan]{v.name}[/cyan]")


@docker_app.command("init")
def docker_init(
    out_dir: Optional[str] = typer.Option(None, "--dir", "-d", help="Directory where docker-compose.yml will be created"),
) -> None:
    """Generate production-ready self-hosted Docker Compose setup (Postgres + Flagsmith + Rust Edge Proxy)."""
    target = Path(out_dir).resolve() if out_dir else Path.cwd()
    files = generate_docker_setup(target)
    console.print(
        Panel.fit(
            f"🚀 [bold green]Docker Compose Stack Generated![/bold green]\n"
            f"  1. [bold white]docker-compose.yml[/bold white] (Flagsmith + Postgres + Rust Edge Proxy)\n"
            f"  2. [bold white]edge-proxy-config.json[/bold white] (Fast local evaluation)\n"
            f"  3. [bold white].env.example[/bold white] (Config & secrets)\n\n"
            f"[dim]Run [bold cyan]docker compose up -d[/bold cyan] to spin up your self-hosted Flagsmith instance![/dim]",
            title="Flagsmith Lens Docker Setup",
            border_style="green",
        )
    )


if __name__ == "__main__":
    app()
