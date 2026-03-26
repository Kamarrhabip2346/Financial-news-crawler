import json
import pytest
from click.testing import CliRunner
from src.cli import cli


@pytest.fixture
def cli_env(tmp_path):
    config_path = str(tmp_path / "config.json")
    db_path = str(tmp_path / "test.db")
    runner = CliRunner()

    def invoke(*args):
        return runner.invoke(cli, ["--config-path", config_path, "--db-path", db_path] + list(args))

    return invoke, tmp_path


def test_add_stock(cli_env):
    invoke, tmp = cli_env
    result = invoke("add", "AAPL", "Apple")
    assert result.exit_code == 0
    assert "Added AAPL" in result.output
    config = json.loads((tmp / "config.json").read_text())
    assert any(s["ticker"] == "AAPL" for s in config["watchlist"])


def test_add_duplicate_stock(cli_env):
    invoke, _ = cli_env
    invoke("add", "AAPL", "Apple")
    result = invoke("add", "AAPL", "Apple")
    assert "already" in result.output.lower()


def test_remove_stock(cli_env):
    invoke, _ = cli_env
    invoke("add", "AAPL", "Apple")
    result = invoke("remove", "AAPL")
    assert result.exit_code == 0
    assert "Removed AAPL" in result.output


def test_remove_nonexistent_stock(cli_env):
    invoke, _ = cli_env
    result = invoke("remove", "AAPL")
    assert "not found" in result.output.lower()


def test_list_empty(cli_env):
    invoke, _ = cli_env
    result = invoke("list")
    assert result.exit_code == 0
    assert "empty" in result.output.lower() or "no stocks" in result.output.lower()


def test_list_stocks(cli_env):
    invoke, _ = cli_env
    invoke("add", "AAPL", "Apple")
    invoke("add", "TSLA", "Tesla")
    result = invoke("list")
    assert "AAPL" in result.output
    assert "TSLA" in result.output
