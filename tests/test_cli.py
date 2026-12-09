import pytest

from research_agent.cli import main


def test_help_exits_zero(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--help"])
    assert e.value.code == 0
    assert "research-agent" in capsys.readouterr().out


def test_cli_step_limit_exits_nonzero_without_a_report(tmp_path, monkeypatch, capsys):
    from langgraph.errors import GraphRecursionError

    def boom(*a, **k):
        raise GraphRecursionError("limit")

    monkeypatch.setattr("research_agent.cli.run_watch", boom)
    p = tmp_path / "w.toml"
    p.write_text('name = "w"\ntopic = "t"\nseeds = ["o/a"]\n')
    assert main(["run", str(p)]) == 1
    assert "limit" in capsys.readouterr().err
