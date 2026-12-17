"""`sage viz`: launches the railtracks visualizer on sage's own logs."""

import sys

import pytest

from sage import cli, viz


@pytest.fixture
def calls(monkeypatch, tmp_path):
    (tmp_path / ".railtracks").mkdir()
    monkeypatch.setenv("SAGE_HOME", str(tmp_path))
    seen = []

    def fake_call(cmd, env):
        seen.append((cmd, env))
        return 0

    monkeypatch.setattr(viz.subprocess, "call", fake_call)
    return seen


def test_sage_viz_serves_beta_ui_on_sage_home(calls, tmp_path):
    assert cli.main(["viz"]) == 0
    [(cmd, env)] = calls
    assert cmd == [sys.executable, "-m", "railtracks.cli", "viz", "--beta"]
    assert env["RAILTRACKS_HOME"] == str(tmp_path)
    assert env["PYTHONIOENCODING"] == "utf-8"


def test_sage_viz_update_and_stable(calls):
    assert cli.main(["viz", "--update", "--stable"]) == 0
    assert [c[0][3:] for c in calls] == [["update"], ["viz"]]


def test_sage_viz_without_logs_says_so(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("SAGE_HOME", str(tmp_path))
    assert cli.main(["viz"]) == 1
    assert "no run logs yet" in capsys.readouterr().err


def test_viz_only_as_first_word(calls, monkeypatch):
    """`sage what is viz` is a question, not the subcommand."""
    monkeypatch.setattr(cli, "load_config", lambda home: (_ for _ in ()).throw(cli.ConfigError("stop")))
    assert cli.main(["what", "is", "viz"]) == 2
    assert calls == []
