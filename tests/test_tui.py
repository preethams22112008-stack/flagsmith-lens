import pytest
from pathlib import Path
from flagsmith_lens.tui.app import FlagsmithLensTUI
from textual.widgets import DataTable, Tabs, Input, Static


@pytest.mark.asyncio
async def test_tui_headless_pilot(tmp_path: Path):
    """Headless automated integration test of the full Terminal UI."""
    app = FlagsmithLensTUI(root_dir=tmp_path)
    async with app.run_test() as pilot:
        # 1. Verify app mounts and initial state
        assert app.current_env == "Development"
        table = app.query_one(DataTable)
        assert table.row_count > 0

        # 2. Test environment switching via Tab
        await pilot.press("tab")
        assert app.current_env == "Staging"

        await pilot.press("tab")
        assert app.current_env == "Production"

        # 3. Test flag search filtering
        await pilot.press("slash")
        search_box = app.query_one("#search-box", Input)
        assert search_box.has_focus
        await pilot.press(*"checkout")
        assert len(app.filtered_flags) == 1
        assert app.filtered_flags[0].name == "new_checkout_flow"

        # 4. Test toggle action on filtered flag
        initial_status = app.filtered_flags[0].enabled
        table.focus()
        await pilot.press("space")
        assert app.filtered_flags[0].enabled != initial_status

        # 5. Test CodeGen action hotkey 'c'
        await pilot.press("c")
        out_types = tmp_path / "types" / "flags.d.ts"
        assert out_types.exists()

        # 6. Test Audit action hotkey 'a' and close modal
        await pilot.press("a")
        # Audit modal opens
        assert len(app.screen_stack) > 1
        await pilot.press("escape")
        assert len(app.screen_stack) == 1

        # 7. Quit app cleanly
        await pilot.press("q")
