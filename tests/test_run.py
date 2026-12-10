from datetime import date

from fakes import DISCOVERY_DOWN, FakeLLM, FakeWeb, release

from research_agent.claims import Failure
from research_agent.cli import main
from research_agent.ports import WebError
from research_agent.run import RunResult, run_watch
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
        "### Failed\n- a/one: KeyError\n"
        "### Uncovered Releases\n- a/one v1.1\n- a/one v1.0\n"
        "### Cost\n- researcher: fake, 0 in / 0 out, $0.0000\n"
    )
    assert r.uncovered == [("a/one", "v1.1"), ("a/one", "v1.0")]
    # the scripted fake has no Researcher reply, so the branch fails; the layout holds regardless
    assert [c["key"] for c in llm.calls] == [("a/one", "researcher", 1)]
    assert [(f.branch, f.kind) for f in r.failures] == [("a/one", "KeyError")]


def test_no_releases_anywhere_omits_uncovered_heading(tmp_path):
    r = run_watch(WATCH, llm=FakeLLM({}), web=FakeWeb(), reports_dir=tmp_path, end_date=END)
    assert "Uncovered" not in r.report_md and "### Cost" in r.report_md


def test_one_seed_whose_releases_fetch_fails_is_named_and_the_rest_report(tmp_path):
    w = FakeWeb(
        {"a/one": WebError("Timeout", "slow"), "b/two": [release("v2", "2026-01-04T00:00:00")]}
    )
    r = run_watch(WATCH, llm=FakeLLM({}), web=w, reports_dir=tmp_path, end_date=END)
    assert (
        "## a/one\nReleases could not be fetched (see Failed).\n\n## b/two\n### v2" in r.report_md
    )
    assert "### Failed\n- a/one: WebError\n- b/two: KeyError\n" in r.report_md
    # a/one is out of coverage and never got a branch
    assert r.uncovered == [("b/two", "v2")]
    assert [f.branch for f in r.failures] == ["a/one", "b/two"]


def test_every_seed_failing_returns_no_report_and_keeps_the_old_one(tmp_path):
    old = tmp_path / "demo" / "2026-01-08.md"
    old.parent.mkdir()
    old.write_text("old")
    w = FakeWeb({s: WebError("Timeout", "slow") for s in WATCH.seeds})
    r = run_watch(WATCH, llm=FakeLLM(DISCOVERY_DOWN), web=w, reports_dir=tmp_path, end_date=END)
    assert (r.report_md, r.report_path) == (None, None)
    assert [f.branch for f in r.failures] == [*WATCH.seeds, "discovery"]
    assert old.read_text() == "old"
    assert [p.name for p in old.parent.iterdir()] == ["2026-01-08.md"]


def test_cli_exits_nonzero_when_every_seed_failed(tmp_path, monkeypatch, capsys):
    failed = RunResult(None, None, [], failures=[Failure("o/a", "KeyError", "x")])
    monkeypatch.setattr("research_agent.cli.run_watch", lambda *a, **k: failed)
    p = tmp_path / "w.toml"
    p.write_text('name = "w"\ntopic = "t"\nseeds = ["o/a"]\n')
    assert main(["run", str(p)]) == 1
    assert "every Seed failed: o/a (KeyError)" in capsys.readouterr().err


def test_cli_invalid_watch_exits_nonzero_naming_field(tmp_path, capsys):
    p = tmp_path / "w.toml"
    p.write_text('name = "BAD"\ntopic = "t"\nseeds = []\n')
    assert main(["run", str(p)]) == 1
    assert "name" in capsys.readouterr().err
