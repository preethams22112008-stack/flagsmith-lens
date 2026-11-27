from __future__ import annotations
import asyncio
from pathlib import Path
from typing import List, Optional

from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import (
    Header,
    Footer,
    Static,
    DataTable,
    Input,
    Tabs,
    Tab,
    Label,
    Button,
)
from textual.screen import ModalScreen
from textual.binding import Binding

from flagsmith_lens.client import FlagsmithClient
from flagsmith_lens.models import FeatureFlag, FeatureType
from flagsmith_lens.codegen.generator import generate_typescript_definitions, write_codegen_file
from flagsmith_lens.scanner.auditor import CodebaseAuditor


class ValueEditModal(ModalScreen[Optional[str]]):
    """Modal dialog to edit remote config values."""

    BINDINGS = [Binding("escape", "dismiss", "Close")]

    def __init__(self, flag: FeatureFlag) -> None:
        super().__init__()
        self.flag = flag

    def compose(self) -> ComposeResult:
        with Vertical(id="modal-dialog"):
            yield Label(f"[bold cyan]Edit Value for: {self.flag.name}[/bold cyan]")
            yield Label(f"Current Value: {self.flag.value}", id="current-val-label")
            yield Input(
                value=str(self.flag.value) if self.flag.value is not None else "",
                placeholder="Enter new value...",
                id="edit-val-input",
            )
            with Horizontal(id="modal-buttons"):
                yield Button("Save", variant="success", id="save-btn")
                yield Button("Cancel", variant="default", id="cancel-btn")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save-btn":
            inp = self.query_one("#edit-val-input", Input)
            self.dismiss(inp.value)
        else:
            self.dismiss(None)


class AuditModal(ModalScreen[None]):
    """Modal dialog showing Codebase Drift Audit results."""

    BINDINGS = [Binding("escape", "dismiss", "Close")]

    def __init__(self, issues_text: str) -> None:
        super().__init__()
        self.issues_text = issues_text

    def compose(self) -> ComposeResult:
        with Vertical(id="audit-modal-dialog"):
            yield Label("[bold yellow]🔍 Codebase Drift & Dead Flag Audit[/bold yellow]")
            yield Static(self.issues_text, id="audit-results-content")
            yield Button("Close (Esc)", variant="primary", id="close-audit-btn")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(None)


class FlagsmithLensTUI(App[None]):
    """The Ultimate Terminal User Interface for Self-Hosted Flagsmith."""

    CSS = """
    Screen {
        background: #0f172a;
        color: #f8fafc;
    }

    #stat-bar {
        height: 4;
        margin: 1 1;
        padding: 0 1;
        background: #1e293b;
        border: round #38bdf8;
    }

    .stat-card {
        width: 1fr;
        content-align: center middle;
        text-style: bold;
    }

    #env-tabs {
        margin: 0 1;
        background: #1e293b;
        color: #94a3b8;
    }

    #search-box {
        margin: 1 1;
        background: #090d16;
        border: tall #475569;
        color: #f1f5f9;
    }

    #table-container {
        height: 1fr;
        margin: 0 1 1 1;
        border: round #64748b;
        background: #0b1120;
    }

    DataTable {
        height: 1fr;
    }

    #modal-dialog, #audit-modal-dialog {
        padding: 2;
        width: 70;
        height: auto;
        border: thick #38bdf8;
        background: #1e293b;
        align: center middle;
    }

    #audit-modal-dialog {
        width: 85;
        height: 80%;
    }

    #audit-results-content {
        height: 1fr;
        overflow-y: scroll;
        margin: 1 0;
        padding: 1;
        background: #0f172a;
        border: solid #475569;
    }

    #modal-buttons {
        height: 3;
        margin-top: 1;
        align: right middle;
    }

    Button {
        margin-left: 1;
    }
    """

    BINDINGS = [
        Binding("space", "toggle_flag", "Toggle Flag", priority=True),
        Binding("tab", "switch_env", "Next Env", priority=True),
        Binding("e", "edit_value", "Edit Value"),
        Binding("c", "run_codegen", "Generate Types"),
        Binding("a", "run_audit", "Audit Codebase"),
        Binding("slash", "focus_search", "Search"),
        Binding("r", "refresh_data", "Refresh"),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(self, root_dir: Optional[Path] = None) -> None:
        super().__init__()
        self.root_dir = root_dir or Path.cwd()
        self.client = FlagsmithClient()
        self.current_env = "Development"
        self.environments = ["Development", "Staging", "Production"]
        self.flags: List[FeatureFlag] = []
        self.filtered_flags: List[FeatureFlag] = []
        self.search_query = ""

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="stat-bar"):
            yield Static("🔥 [bold cyan]Flagsmith Lens[/bold cyan]\nSelf-Hosted DevTool", classes="stat-card", id="card-title")
            yield Static("⚡ [bold green]Edge Proxy[/bold green]\n~0.8ms (Rust Cache)", classes="stat-card", id="card-edge")
            yield Static("🚩 [bold white]Active Flags[/bold white]\n--", classes="stat-card", id="card-flags")
            yield Static("🛡️ [bold yellow]Audit Status[/bold yellow]\nScan Ready", classes="stat-card", id="card-audit")

        yield Tabs(
            Tab("Development", id="tab-Development"),
            Tab("Staging", id="tab-Staging"),
            Tab("Production", id="tab-Production"),
            id="env-tabs",
        )

        yield Input(placeholder="🔍 Search flags by name, tag, or type... (Press / to focus)", id="search-box")

        with Container(id="table-container"):
            yield DataTable(id="flags-table")

        yield Footer()

    async def on_mount(self) -> None:
        table = self.query_one(DataTable)
        table.cursor_type = "row"
        table.add_columns("Status", "Flag Key", "Type", "Current Value", "Tags", "Overrides")
        await self.load_flags()

    async def load_flags(self) -> None:
        self.flags = await self.client.get_flags(self.current_env)
        self.apply_filter()
        self.update_stats()

    def apply_filter(self) -> None:
        q = self.search_query.lower().strip()
        if not q:
            self.filtered_flags = self.flags
        else:
            self.filtered_flags = [
                f for f in self.flags
                if q in f.name.lower()
                or q in f.type.value.lower()
                or any(q in t.lower() for t in f.tags)
                or q in (f.description or "").lower()
            ]
        self.render_table()

    def render_table(self) -> None:
        table = self.query_one(DataTable)
        table.clear()

        for flag in self.filtered_flags:
            if flag.enabled:
                status = "[bold green]● ON[/bold green]"
            else:
                status = "[dim red]○ OFF[/dim red]"

            type_styled = f"[cyan]{flag.type.value}[/cyan]"
            val_str = str(flag.value) if flag.value is not None else "[dim]null[/dim]"
            tags_str = ", ".join(flag.tags) if flag.tags else "[dim]none[/dim]"
            overrides = str(flag.segment_overrides_count)

            table.add_row(status, f"[bold]{flag.name}[/bold]", type_styled, val_str, tags_str, overrides, key=flag.name)

    def update_stats(self) -> None:
        total = len(self.flags)
        enabled = sum(1 for f in self.flags if f.enabled)
        card_flags = self.query_one("#card-flags", Static)
        card_flags.update(f"🚩 [bold white]Active Flags[/bold white]\n{enabled} / {total} ON")

    def get_selected_flag(self) -> Optional[FeatureFlag]:
        table = self.query_one(DataTable)
        if table.cursor_row is not None and table.cursor_row < len(self.filtered_flags):
            return self.filtered_flags[table.cursor_row]
        return None

    async def action_toggle_flag(self) -> None:
        flag = self.get_selected_flag()
        if not flag:
            return
        updated = await self.client.toggle_flag(self.current_env, flag.name)
        if updated:
            flag.enabled = updated.enabled
            self.apply_filter()
            self.update_stats()
            self.notify(f"Flag '{flag.name}' is now {'ON' if flag.enabled else 'OFF'} in {self.current_env}", timeout=2.5)

    def action_switch_env(self) -> None:
        idx = self.environments.index(self.current_env)
        next_idx = (idx + 1) % len(self.environments)
        self.current_env = self.environments[next_idx]
        tabs = self.query_one(Tabs)
        tabs.active = f"tab-{self.current_env}"

    async def on_tabs_tab_activated(self, event: Tabs.TabActivated) -> None:
        new_env = event.tab.label.plain
        if new_env in self.environments:
            self.current_env = new_env
            await self.load_flags()
            self.notify(f"Switched to environment: [bold cyan]{self.current_env}[/bold cyan]")

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "search-box":
            self.search_query = event.value
            self.apply_filter()

    def action_focus_search(self) -> None:
        self.query_one("#search-box", Input).focus()

    def action_edit_value(self) -> None:
        flag = self.get_selected_flag()
        if not flag:
            return

        def handle_edit(new_val: Optional[str]) -> None:
            if new_val is not None:
                asyncio.create_task(self._apply_val_update(flag.name, new_val))

        self.push_screen(ValueEditModal(flag), handle_edit)

    async def _apply_val_update(self, flag_name: str, new_val: str) -> None:
        await self.client.update_flag_value(self.current_env, flag_name, new_val)
        await self.load_flags()
        self.notify(f"Updated value for '{flag_name}'", timeout=2.5)

    def action_run_codegen(self) -> None:
        ts_code = generate_typescript_definitions(self.flags)
        out_path = self.root_dir / "types" / "flags.d.ts"
        write_codegen_file(ts_code, out_path)
        self.notify(f"✅ Generated strict types: {out_path.name} ({len(self.flags)} flags)", title="CodeGen Complete", timeout=3.5)

    def action_run_audit(self) -> None:
        auditor = CodebaseAuditor(self.root_dir)
        issues = auditor.scan(self.flags)

        card_audit = self.query_one("#card-audit", Static)
        errors = [i for i in issues if i.severity.value == "ERROR"]
        warnings = [i for i in issues if i.severity.value == "WARNING"]

        if errors:
            card_audit.update(f"🛡️ [bold red]Audit Status[/bold red]\n{len(errors)} Ghost Flags!")
        elif warnings:
            card_audit.update(f"🛡️ [bold yellow]Audit Status[/bold yellow]\n{len(warnings)} Dead Flags")
        else:
            card_audit.update("🛡️ [bold green]Audit Status[/bold green]\n100% Clean Code")

        # Format report
        lines = []
        if not issues:
            lines.append("[bold green]✨ No codebase drift detected! All flags match Flagsmith schema.[/bold green]")
        else:
            for iss in issues:
                color = "red" if iss.severity.value == "ERROR" else "yellow"
                lines.append(f"[{color}][bold]{iss.severity.value}[/bold] {iss.message}[/{color}]")
                lines.append(f"  📁 [cyan]{iss.file_path}:{iss.line_number}[/cyan]")
                lines.append(f"  💡 [dim]{iss.suggestion}[/dim]\n")

        self.push_screen(AuditModal("\n".join(lines)))

    async def action_refresh_data(self) -> None:
        await self.load_flags()
        self.notify("Refreshed flags from Flagsmith", timeout=1.5)
