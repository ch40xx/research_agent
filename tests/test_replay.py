import json
import socket
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from fakes import FakeLLM, FakeWeb, release, reply
from test_graph import claim, ruling, submit

from research_agent.claims import Verdict
from research_agent.cli import main
from research_agent.ports import Page, ToolCall, WebError
from research_agent.replay import (
    RecordingLLM,
    RecordingWeb,
    ReplayLLM,
    ReplayMiss,
    ReplayWeb,
)
from research_agent.run import run_watch
from research_agent.watch import Watch

SINCE = datetime(2026, 1, 1, tzinfo=UTC)
THIN = Path(__file__).parent / "fixtures" / "replay" / "thin"


def test_llm_round_trip_keeps_tool_calls_and_reparses_the_schema(tmp_path):
    inner = FakeLLM(
        {
            ("a/one", "researcher", 1): reply("hi", [ToolCall("t1", "fetch", {"url": "u"})]),
            ("a/one", "critic", 1): ruling("unsupported", "no"),
            ("a/one", "researcher", 2): reply("again"),
        }
    )
    rec = RecordingLLM(inner, tmp_path)
    live = [
        rec.chat(branch="a/one", role="researcher", messages=[]),
        rec.chat(branch="a/one", role="critic", messages=[], schema=Verdict),
        rec.chat(branch="a/one", role="researcher", messages=[]),
    ]
    assert sorted(json.loads((tmp_path / "llm.json").read_text())) == [
        "a/one|critic|1",
        "a/one|researcher|1",
        "a/one|researcher|2",
    ]
    play = ReplayLLM(tmp_path)
    assert play.chat(branch="a/one", role="researcher", messages=[]) == live[0]
    assert play.chat(branch="a/one", role="critic", messages=[], schema=Verdict) == live[1]
    assert play.chat(branch="a/one", role="researcher", messages=[]) == live[2]


def test_llm_error_is_replayed_with_the_same_kind_and_message(tmp_path):
    rec = RecordingLLM(FakeLLM({("b", "critic", 1): ConnectionError("down")}), tmp_path)
    with pytest.raises(ConnectionError):
        rec.chat(branch="b", role="critic", messages=[])
    with pytest.raises(Exception, match="down") as e:
        ReplayLLM(tmp_path).chat(branch="b", role="critic", messages=[])
    assert type(e.value).__name__ == "ConnectionError"


def test_turns_count_per_branch_and_role_across_threads(tmp_path):
    rec = RecordingLLM(FakeLLM({}), tmp_path)

    def call(_):
        # the fake has no script, so every call errors; the recorder still takes a turn
        with pytest.raises(KeyError):
            rec.chat(branch="a", role="critic", messages=[])

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(call, range(200)))
    assert set(json.loads((tmp_path / "llm.json").read_text())) == {
        f"a|critic|{n}" for n in range(1, 201)
    }


def test_web_round_trip_and_recorded_error(tmp_path):
    page = Page("http://x/a", "http://x/b", "text")
    inner = FakeWeb(
        {"a/one": [release("v1", "2026-01-03T00:00:00", body="b"), release("v0", "2025-01-01")]},
        {"http://x/a": page},
        {"q": ["http://x/1"]},
    )
    rec = RecordingWeb(inner, tmp_path)
    releases = rec.releases("a/one", SINCE)
    assert (rec.fetch("http://x/a"), rec.search("q")) == (page, ["http://x/1"])
    with pytest.raises(WebError):
        rec.fetch("http://x/missing")
    assert sorted(json.loads((tmp_path / "web.json").read_text())) == [
        "fetch|http://x/a",
        "fetch|http://x/missing",
        "releases|a/one|2026-01-01T00:00:00+00:00",
        "search|q",
    ]
    play = ReplayWeb(tmp_path)
    assert play.releases("a/one", SINCE) == releases
    assert (play.fetch("http://x/a"), play.search("q")) == (page, ["http://x/1"])
    with pytest.raises(WebError) as e:
        play.fetch("http://x/missing")
    assert (e.value.kind, e.value.message) == ("NotFound", "http://x/missing")


def test_a_missing_key_raises_replay_miss_naming_the_key(tmp_path):
    with pytest.raises(ReplayMiss) as e:
        ReplayLLM(tmp_path).chat(branch="a/one", role="critic", messages=[])
    assert e.value.key == "a/one|critic|1" and "a/one|critic|1" in str(e.value)
    with pytest.raises(ReplayMiss, match=r"search\|nope"):
        ReplayWeb(tmp_path).search("nope")


def test_recordings_hold_responses_only(tmp_path):
    secret = "sk-SECRET-TOKEN"
    llm = RecordingLLM(FakeLLM({("a", "critic", 1): reply("ok")}), tmp_path)
    llm.chat(branch="a", role="critic", messages=[{"role": "user", "content": secret}])
    web = RecordingWeb(FakeWeb(searches={f"find {secret}": []}), tmp_path)
    web.search(f"find {secret}")
    # the query is a key, not a credential; the message body is a request and must not be kept
    assert secret not in (tmp_path / "llm.json").read_text()
    assert "Authorization" not in (tmp_path / "web.json").read_text()


# --- the CLI offline, on a recording made from fakes ---

END = date(2026, 1, 8)
ONE = release("v1", "2026-01-06T00:00:00", body="Added streaming support.")
WATCH = Watch(name="demo", topic="t", seeds=["a/one"])
SCRIPT = {
    ("a/one", "researcher", 1): submit(claim("Streaming works.", "Added streaming support.", ONE)),
    ("a/one", "critic", 1): ruling(),
}


@pytest.fixture
def recorded(tmp_path, monkeypatch):
    run_watch(
        WATCH,
        llm=RecordingLLM(FakeLLM(SCRIPT), tmp_path / "tape"),
        web=RecordingWeb(FakeWeb({"a/one": [ONE]}), tmp_path / "tape"),
        reports_dir=tmp_path / "recorded-reports",
        end_date=END,
    )
    (tmp_path / "w.toml").write_text('name = "demo"\ntopic = "t"\nseeds = ["a/one"]\n')
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RESEARCH_AGENT_DB", str(tmp_path / "db.sqlite"))

    def no_network(*a, **k):
        raise AssertionError("network call during replay")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    return tmp_path


def test_cli_replay_writes_the_report_and_the_run_offline(recorded):
    code = main(["run", "w.toml", "--end-date", "2026-01-08", "--replay", str(recorded / "tape")])
    assert code == 0
    report = (recorded / "reports" / "demo" / "2026-01-08.md").read_text()
    assert "Streaming works." in report
    with sqlite3.connect(recorded / "db.sqlite") as conn:
        assert conn.execute("select report_md from runs").fetchall() == [(report,)]


def test_cli_replay_miss_exits_nonzero_with_no_report_and_names_the_key(recorded, capsys):
    tape = recorded / "tape" / "llm.json"
    data = json.loads(tape.read_text())
    del data["a/one|critic|1"]
    tape.write_text(json.dumps(data))
    old = recorded / "reports" / "demo" / "2026-01-08.md"
    old.parent.mkdir(parents=True)
    old.write_text("old")
    code = main(["run", "w.toml", "--end-date", "2026-01-08", "--replay", str(recorded / "tape")])
    assert code == 1
    assert "a/one|critic|1" in capsys.readouterr().err
    assert old.read_text() == "old" and not (recorded / "db.sqlite").exists()


def test_record_and_replay_are_mutually_exclusive(tmp_path):
    with pytest.raises(SystemExit) as e:
        main(["run", "w.toml", "--record", "a", "--replay", "b"])
    assert e.value.code == 2


# --- Seam 2 on the real recording; the watcher makes it with `make record-fixture` ---


@pytest.mark.skipif(
    not THIN.exists(), reason="run `make record-fixture` to record tests/fixtures/replay/thin"
)
@pytest.mark.xfail(
    reason="ADR-0023 lets Claims through that the recording's guard rejected, so a Critic call "
    "is missing from it; re-record in the Ship gate (number-pre-check spec, Addendum)"
)
def test_thin_recording_replays_offline(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RESEARCH_AGENT_DB", str(tmp_path / "db.sqlite"))

    def no_network(*a, **k):
        raise AssertionError("network call during replay")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    watch = Path(__file__).parent / "fixtures" / "watch.toml"
    assert main(["run", str(watch), "--end-date", "2026-12-06", "--replay", str(THIN)]) == 0
    report = (tmp_path / "reports" / "thin" / "2026-12-06.md").read_text()
    with sqlite3.connect(tmp_path / "db.sqlite") as conn:
        assert conn.execute("select report_md from runs").fetchall() == [(report,)]
