import os
import sqlite3
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "06"))
from test_06 import LLM, Web, claim, rel, submit  # noqa: E402

from research_agent.ports import WebError  # noqa: E402
from research_agent.run import run_watch  # noqa: E402
from research_agent.watch import Watch  # noqa: E402

B = {"discovery_searches": 0, "discovery_fetches": 0}
END = date(2026, 12, 6)


def go(tmp_path, llm, web, seeds=("o/a",), name="w1", end=END):
    w = Watch(name=name, topic="t", seeds=list(seeds), budget=B)
    return run_watch(
        w,
        llm=llm,
        web=web,
        reports_dir=tmp_path / "r",
        db_path=tmp_path / "db" / "s.sqlite",
        end_date=end,
    )


def table(tmp_path, name):
    con = sqlite3.connect(tmp_path / "db" / "s.sqlite")
    try:
        cur = con.execute(f"select * from {name}")
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r, strict=True)) for r in cur.fetchall()], cols
    finally:
        con.close()


def rows(tmp_path, name):
    return table(tmp_path, name)[0]


def good():
    return LLM([submit(claim("v1"))])


def web():
    return Web({"o/a": [rel("o/a", "v1")]})


def test_creates_db_folder_and_tables(tmp_path):
    go(tmp_path, good(), web())
    con = sqlite3.connect(tmp_path / "db" / "s.sqlite")
    names = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
    assert {"runs", "claims", "checks"} <= names


def test_run_row_has_report_and_columns(tmp_path):
    r = go(tmp_path, good(), web())
    rs, cols = table(tmp_path, "runs")
    assert {"watch", "end_date", "models", "usage", "cost", "coverage", "report_md"} <= set(cols)
    assert len(rs) == 1
    assert rs[0]["watch"] == "w1" and "2026-12-06" in str(rs[0]["end_date"])
    assert rs[0]["report_md"] == r.report_md == r.report_path.read_text()


def test_claim_columns(tmp_path):
    go(tmp_path, good(), web())
    cs, cols = table(tmp_path, "claims")
    want = {
        "claim_id",
        "branch",
        "version",
        "text",
        "source_url",
        "evidence",
        "release_tag",
        "status",
    }
    assert want <= set(cols)
    assert len(cs) == 1
    assert cs[0]["claim_id"] == "o/a-1" and cs[0]["status"] == "supported"
    assert cs[0]["release_tag"] == "v1" and cs[0]["text"] == "claim-v1"


def test_rerun_same_key_one_run_no_dup_claims(tmp_path):
    go(tmp_path, good(), web())
    go(tmp_path, good(), web())
    assert len(rows(tmp_path, "runs")) == 1
    assert len(rows(tmp_path, "claims")) == 1
    assert len(rows(tmp_path, "checks")) == 1


def test_rerun_replaces_content(tmp_path):
    r1 = go(tmp_path, good(), web())
    r2 = go(tmp_path, LLM([submit({**claim("v1"), "text": "second-run-text"})]), web())
    assert r1.report_path == r2.report_path
    assert "second-run-text" in r2.report_path.read_text()
    assert [c["text"] for c in rows(tmp_path, "claims")] == ["second-run-text"]
    assert "second-run-text" in rows(tmp_path, "runs")[0]["report_md"]


def test_different_end_date_and_watch_are_separate_runs(tmp_path):
    go(tmp_path, good(), web())
    go(tmp_path, good(), web(), end=date(2026, 12, 7))
    go(tmp_path, good(), web(), name="w2")
    assert len(rows(tmp_path, "runs")) == 3


def test_all_versions_stored_with_checks(tmp_path):
    bad = {**claim("v1"), "evidence": "never appears in the notes"}
    go(tmp_path, LLM([submit(bad), submit({**claim("v1"), "id": "o/a-1"})]), web())
    cs = sorted(rows(tmp_path, "claims"), key=lambda c: c["version"])
    assert [c["version"] for c in cs] == [1, 2]
    assert cs[-1]["status"] == "supported"
    assert len(rows(tmp_path, "checks")) >= 2


def test_dropped_claim_versions_stored(tmp_path):
    llm = LLM(
        [submit(claim("v1")), submit({**claim("v1"), "id": "o/a-1"})],
        critic=lambda k: "unsupported",
    )
    go(tmp_path, llm, web())
    cs = rows(tmp_path, "claims")
    assert len(cs) == 3  # first draft + 2 revisions
    assert "dropped" in {c["status"] for c in cs}


class Boom(Web):
    def releases(self, seed, since):
        raise WebError("boom", "x")


def test_all_seeds_fail_keeps_old_report_and_rows(tmp_path):
    r1 = go(tmp_path, good(), web())
    old = r1.report_path.read_text()
    before = [rows(tmp_path, t) for t in ("runs", "claims", "checks")]
    r2 = go(tmp_path, LLM([submit(claim("v1"))], discovery_down=True), Boom({}))
    assert r2.report_md is None and r2.report_path is None
    assert r1.report_path.read_text() == old
    assert before == [rows(tmp_path, t) for t in ("runs", "claims", "checks")]


def test_no_db_path_still_writes_report(tmp_path):
    w = Watch(name="w1", topic="t", seeds=["o/a"], budget=B)
    r = run_watch(w, llm=good(), web=web(), reports_dir=tmp_path / "r", end_date=END)
    assert r.report_path.exists()


def test_store_write_failure_leaves_old_report(tmp_path):
    r1 = go(tmp_path, good(), web())
    old = r1.report_path.read_text()
    bad = tmp_path / "dbdir"
    bad.mkdir()  # a directory is not a database: the store write must fail
    w = Watch(name="w1", topic="t", seeds=["o/a"], budget=B)
    llm = LLM([submit({**claim("v1"), "text": "new-text"})])
    try:
        run_watch(w, llm=llm, web=web(), reports_dir=tmp_path / "r", db_path=bad, end_date=END)
    except Exception:
        pass
    assert r1.report_path.read_text() == old


def cli(tmp_path, args):
    env = {**os.environ, "RESEARCH_AGENT_DB": str(tmp_path / "cli.sqlite")}
    return subprocess.run(
        [
            "uv",
            "run",
            "--project",
            str(Path(__file__).resolve().parents[3]),
            "research-agent",
            "run",
            *args,
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


def test_cli_invalid_watch_name_nonzero_no_report(tmp_path):
    w = tmp_path / "bad.toml"
    w.write_text('name = "Bad Name"\ntopic = "t"\nseeds = ["o/a"]\n')
    assert cli(tmp_path, [str(w), "--end-date", "2026-12-06"]).returncode != 0
    assert not list(tmp_path.rglob("*.md"))


def test_cli_unknown_key_nonzero(tmp_path):
    w = tmp_path / "bad.toml"
    w.write_text('name = "ok"\ntopic = "t"\nseeds = ["o/a"]\nbogus = 1\n')
    assert cli(tmp_path, [str(w)]).returncode != 0


def test_cli_missing_watch_file_nonzero(tmp_path):
    assert cli(tmp_path, [str(tmp_path / "nope.toml")]).returncode != 0
