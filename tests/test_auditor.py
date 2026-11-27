import pytest
from pathlib import Path
from flagsmith_lens.models import FeatureFlag, FeatureType
from flagsmith_lens.scanner.auditor import CodebaseAuditor


def test_codebase_auditor_detects_ghost_and_dead_flags(tmp_path: Path):
    # Setup test flags:
    # 'active_flag' exists in Flagsmith
    # 'legacy_dead_flag' is legacy 100% rollout
    flags = [
        FeatureFlag(name="active_flag", type=FeatureType.STANDARD, enabled=True, tags=[]),
        FeatureFlag(name="dark_mode_theme", type=FeatureType.STANDARD, enabled=True, tags=["ui", "legacy"]),
    ]

    # Create dummy source code file calling an active flag, a ghost flag, and a dead flag
    src_file = tmp_path / "app.ts"
    src_file.write_text("""
    if (flagsmith.isFeatureEnabled("active_flag")) {
        console.log("active");
    }
    if (flagsmith.isFeatureEnabled("unregistered_ghost_flag")) {
        console.log("ghost");
    }
    if (flagsmith.isFeatureEnabled("dark_mode_theme")) {
        console.log("dead");
    }
    """)

    auditor = CodebaseAuditor(tmp_path)
    issues = auditor.scan(flags)

    assert len(issues) == 2

    # Check ghost flag error
    ghost_issue = next(i for i in issues if i.severity.value == "ERROR")
    assert ghost_issue.flag_key == "unregistered_ghost_flag"
    assert "Ghost Flag detected" in ghost_issue.message

    # Check dead flag warning
    dead_issue = next(i for i in issues if i.severity.value == "WARNING")
    assert dead_issue.flag_key == "dark_mode_theme"
    assert "Dead Flag technical debt" in dead_issue.message
