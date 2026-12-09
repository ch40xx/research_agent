import sqlite3
from datetime import date

import pytest
from fakes import DISCOVERY_DOWN, FakeLLM, FakeWeb, release
from test_graph import ONE, claim, ruling, submit

from research_agent.cli import main
from research_agent.ports import WebError
from research_agent.run import run_watch
from research_agent.watch import Watch

END = date(2026, 1, 8)
WATCH = Watch(name="demo", topic="t", seeds=["a/one"])
GOOD = {
    ("a/one", "researcher", 1): submit(claim("Fixed.", "Fixed a crash.")),
    ("a/one", "critic", 1): ruling(),
}


def go(tmp_path, script=GOOD, web=None, **kw):
    return run_watch(
        WATCH,
        llm=FakeLLM(script),
        web=web or FakeWeb({"a/one": [ONE]}),
        reports_dir=tmp_path / "reports",
        db_path=tmp_path / "data" / "r.sqlite",
        end_date=END,
        **kw,
    )


def rows(tmp_path, sql):
    with sqlite3.connect(tmp_path / "data" / "r.sqlite") as c:
        return c.execute(sql).fetchall()


def test_a_rerun_with_the_same_key_leaves_one_run_and_no_duplicate_claims(tmp_path):
    go(tmp_path)
    r = go(tmp_path)
    assert rows(tmp_path, "SELECT watch, end_date, report_md FROM runs") == [
        ("demo", "2026-01-08", r.report_md)
    ]
    assert rows(tmp_path, "SELECT claim_id, status FROM claims") == [("a/one-1", "supported")]
    assert rows(tmp_path, "SELECT count(*) FROM checks") == [(1,)]
    assert [p.name for p in (tmp_path / "reports" / "demo").iterdir()] == ["2026-01-08.md"]


def test_another_end_date_is_another_run(tmp_path):
    go(tmp_path)
    run_watch(
        WATCH,
        llm=FakeLLM(GOOD),
        web=FakeWeb({"a/one": [ONE]}),
        reports_dir=tmp_path / "reports",
        db_path=tmp_path / "data" / "r.sqlite",
        end_date=date(2026, 1, 9),
    )
    assert rows(tmp_path, "SELECT count(*) FROM runs") == [(2,)]


def test_when_every_seed_fails_the_old_report_and_rows_stay(tmp_path):
    first = go(tmp_path)
    r = go(tmp_path, DISCOVERY_DOWN, FakeWeb({"a/one": WebError("Timeout", "slow")}))
    assert r.report_md is None
    assert first.report_path.read_text() == first.report_md
    assert rows(tmp_path, "SELECT report_md FROM runs") == [(first.report_md,)]
    assert rows(tmp_path, "SELECT count(*) FROM claims") == [(1,)]


def test_a_failing_store_write_keeps_the_old_file_and_rows(tmp_path, monkeypatch):
    first = go(tmp_path)

    def boom(*a, **k):
        raise sqlite3.OperationalError("disk full")

    monkeypatch.setattr("research_agent.run.replace_run", boom)
    with pytest.raises(sqlite3.OperationalError):
        go(
            tmp_path,
            script={**GOOD, ("a/one", "researcher", 1): submit(claim("New.", "Fixed a crash."))},
        )
    assert first.report_path.read_text() == first.report_md
    assert rows(tmp_path, "SELECT text FROM claims") == [("Fixed.",)]
    assert [p.name for p in first.report_path.parent.iterdir()] == ["2026-01-08.md"]


def test_every_draft_version_is_stored_with_its_own_checks(tmp_path):
    script = {
        ("a/one", "researcher", 1): submit(claim("Invented.", "Added telepathy.")),
        ("a/one", "researcher", 2): submit(claim("Fixed.", "Fixed a crash.", id="a/one-1")),
        ("a/one", "critic", 1): ruling(),
    }
    go(tmp_path, script)
    assert rows(
        tmp_path,
        'SELECT c.version, c.text, c.status, k."by", k.result FROM claims c '
        "JOIN checks k ON k.claim = c.id ORDER BY c.version",
    ) == [
        (1, "Invented.", "superseded", "guard", "unsupported"),
        (2, "Fixed.", "supported", "critic", "supported"),
    ]


def test_run_row_holds_models_cost_and_coverage(tmp_path):
    two = release("v2", "2026-01-07T00:00:00", body="Other.")
    go(tmp_path, web=FakeWeb({"a/one": [ONE, two]}))
    ((models, cost, coverage),) = rows(tmp_path, "SELECT models, cost, coverage FROM runs")
    assert models == '{"researcher": ["fake"], "critic": ["fake"]}'
    assert cost == 0.0
    assert coverage == '{"covered": 1, "total": 2}'


def test_cli_uses_the_env_db_and_a_store_failure_exits_nonzero(tmp_path, monkeypatch, capsys):
    p = tmp_path / "w.toml"
    p.write_text('name = "w"\ntopic = "t"\nseeds = ["o/a"]\n')
    monkeypatch.setenv("RESEARCH_AGENT_DB", str(tmp_path))  # a directory is not a database
    monkeypatch.setattr("research_agent.cli.LLMPort", lambda: FakeLLM(GOOD))
    monkeypatch.setattr("research_agent.cli.GitHubWeb", lambda: FakeWeb({"o/a": [ONE]}))
    monkeypatch.chdir(tmp_path)
    assert main(["run", str(p), "--end-date", "2026-01-08"]) == 1
    assert "error:" in capsys.readouterr().err
