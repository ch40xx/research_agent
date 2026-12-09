from datetime import date

import pytest
from fakes import FakeLLM, FakeWeb, release

from research_agent.cli import main
from research_agent.ports import WebError
from research_agent.run import run_watch
from research_agent.watch import Watch

WATCH = Watch(name="demo", topic="t", seeds=["a/one", "b/two", "c/three"])
END = date(2026, 1, 8)


def web():
    return FakeWeb(
        {
            "a/one": [
                release("v1.1", "2026-01-06T00:00:00"),
                release("v1.0", "2026-01-03T00:00:00"),
                release("old", "2025-12-01T00:00:00"),
                release("draft", "2026-01-04T00:00:00", draft=True),
            ],
            "b/two": [release("rc", "2026-01-04T00:00:00", prerelease=True)],
        }
    )


def test_report_lists_every_seed_tags_and_uncovered_when_the_branch_fails(tmp_path):
    llm = FakeLLM({})
    r = run_watch(WATCH, llm=llm, web=web(), reports_dir=tmp_path, end_date=END)
    assert r.report_path == tmp_path / "demo" / "2026-01-08.md"
    assert r.report_path.read_text() == r.report_md
    assert r.report_md == (
        "# demo: week ending 2026-01-08\n\n"
        "## a/one\n### v1.1\n\n### v1.0\n\n"
        "## b/two\nNo Releases this week.\n\n"
        "## c/three\nNo Releases this week.\n\n"
        "## Found this week\nNothing found.\n\n---\n"
        "### Uncovered Releases\n- a/one v1.1\n- a/one v1.0\n"
        "### Cost\n- no model calls\n"
    )
    assert r.uncovered == [("a/one", "v1.1"), ("a/one", "v1.0")]
    # the scripted fake has no Researcher reply, so the branch fails; the layout holds regardless
    assert [c["key"] for c in llm.calls] == [("a/one", "researcher", 1)]
    assert [(f.branch, f.kind) for f in r.failures] == [("a/one", "KeyError")]


def test_no_releases_anywhere_omits_uncovered_heading(tmp_path):
    r = run_watch(WATCH, llm=FakeLLM({}), web=FakeWeb(), reports_dir=tmp_path, end_date=END)
    assert "Uncovered" not in r.report_md and "### Cost\n- no model calls" in r.report_md


def test_releases_error_ends_the_run_without_a_report(tmp_path):
    w = FakeWeb({"a/one": WebError("Timeout", "slow")})
    with pytest.raises(WebError):
        run_watch(WATCH, llm=FakeLLM({}), web=w, reports_dir=tmp_path, end_date=END)
    assert not list(tmp_path.iterdir())


def test_cli_invalid_watch_exits_nonzero_naming_field(tmp_path, capsys):
    p = tmp_path / "w.toml"
    p.write_text('name = "BAD"\ntopic = "t"\nseeds = []\n')
    assert main(["run", str(p)]) == 1
    assert "name" in capsys.readouterr().err
