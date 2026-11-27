from typer.testing import CliRunner
from flagsmith_lens.cli import app

runner = CliRunner()


def test_cli_help():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "Flagsmith Lens" in result.output


def test_cli_list():
    result = runner.invoke(app, ["list", "--env", "Development"])
    assert result.exit_code == 0
    assert "new_checkout_flow" in result.output
    assert "ai_assistant_model" in result.output


def test_cli_toggle():
    result = runner.invoke(app, ["toggle", "kill_switch_recommendations", "--env", "Development"])
    assert result.exit_code == 0
    assert "kill_switch_recommendations" in result.output


def test_cli_codegen(tmp_path):
    out_file = tmp_path / "test_flags.d.ts"
    result = runner.invoke(app, ["codegen", "--lang", "ts", "--out", str(out_file)])
    assert result.exit_code == 0
    assert out_file.exists()
    assert "FeatureFlagKey" in out_file.read_text()


def test_cli_audit(tmp_path):
    src_file = tmp_path / "test.ts"
    src_file.write_text('flagsmith.isFeatureEnabled("non_existent_flag");')
    result = runner.invoke(app, ["audit", "--dir", str(tmp_path)])
    assert result.exit_code == 0
    assert "Ghost Flag detected" in result.output


def test_cli_docker_init(tmp_path):
    result = runner.invoke(app, ["docker", "init", "--dir", str(tmp_path)])
    assert result.exit_code == 0
    assert (tmp_path / "docker-compose.yml").exists()
    assert (tmp_path / "edge-proxy-config.json").exists()
