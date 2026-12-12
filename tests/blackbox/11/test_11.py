"""Slice 11: read-only MCP server over stdio, on a store seeded through run_watch."""

import asyncio
import hashlib
import os
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "06"))
from fastmcp import Client  # noqa: E402
from fastmcp.client.transports import StdioTransport  # noqa: E402
from test_06 import LLM, Web, claim, rel, submit  # noqa: E402

from research_agent.run import run_watch  # noqa: E402
from research_agent.watch import Watch  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
B = {"discovery_searches": 0, "discovery_fetches": 0}


def seed(db, rdir, name, topic, end, claims_text, critic=None, n_rel=1):
    # the release states every number a Claim text may carry (number pre-check)
    nums = " ".join(str(i) for i in range(25))
    cs = [{**claim("v1"), "text": t, "evidence": nums} for t in claims_text]
    w = Watch(name=name, topic=topic, seeds=["o/a"], budget=B)
    r = rel("o/a", "v1")
    r.body = nums + " " + r.body
    r.published_at = datetime.combine(end - timedelta(days=2), datetime.min.time(), tzinfo=UTC)
    web = Web({"o/a": [r]})
    run_watch(
        w,
        llm=LLM([submit(*cs)], critic=critic),
        web=web,
        reports_dir=rdir,
        db_path=db,
        end_date=end,
    )


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    d = tmp_path_factory.mktemp("s11")
    db, rd = d / "s.sqlite", d / "r"
    seed(db, rd, "w1", "alpha topic", date(2026, 12, 6), ["Alpha one", "Alpha two"])
    seed(db, rd, "w1", "alpha topic", date(2026, 12, 13), ["Alpha newer", "Alpha three"])
    seed(db, rd, "w2", "beta topic", date(2026, 12, 6), ["Beta alpha thing"])
    # critic says unsupported for everything: claim is dropped, never searchable
    seed(
        db,
        rd,
        "w3",
        "gamma",
        date(2026, 12, 6),
        ["Zzdropped claim"],
        critic=lambda k: "unsupported",
    )
    return db


def call(db, tool, args=None, expect_error=False):
    env = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"], "RESEARCH_AGENT_DB": str(db)}
    tr = StdioTransport(
        command="uv",
        args=["run", "--directory", str(ROOT), "research-agent", "mcp"],
        env=env,
        cwd=str(ROOT),
    )

    async def go():
        async with Client(tr) as c:
            if tool == "__list__":
                return await c.list_tools()
            return await c.call_tool(tool, args or {}, raise_on_error=not expect_error)

    return asyncio.run(go())


def data(r):
    d = r.data
    if isinstance(d, dict) and set(d) == {"result"}:
        d = d["result"]
    return d


def digest(db):
    return hashlib.sha256(Path(db).read_bytes()).hexdigest()


def test_exactly_three_read_tools(store):
    names = {t.name for t in call(store, "__list__")}
    assert names == {"list_watches", "get_report", "search_claims"}


def test_descriptions_say_quoted_data_not_instructions(store):
    for t in call(store, "__list__"):
        if t.name == "search_claims":
            d = (t.description or "").lower()
            assert "instruction" in d and ("data" in d or "quoted" in d)


def test_list_watches_shape(store):
    ws = {w["name"]: w for w in data(call(store, "list_watches"))}
    assert set(ws) == {"w1", "w2", "w3"}
    assert set(ws["w1"]) == {"name", "topic", "latest_end_date"}
    assert ws["w1"]["topic"] == "alpha topic"
    assert ws["w2"]["topic"] == "beta topic"
    assert "2026-12-13" in str(ws["w1"]["latest_end_date"])
    assert "2026-12-06" in str(ws["w2"]["latest_end_date"])


def test_get_report_latest_and_by_date(store):
    latest = data(call(store, "get_report", {"watch": "w1"}))
    old = data(call(store, "get_report", {"watch": "w1", "end_date": "2026-12-06"}))
    assert isinstance(latest, str) and "Alpha newer" in latest and "Alpha one" not in latest
    assert "Alpha one" in old and "Alpha newer" not in old


def test_unknown_watch_names_it(store):
    r = call(store, "get_report", {"watch": "nope-watch"}, expect_error=True)
    assert r.is_error and "nope-watch" in str(r.content[0].text)


def test_unknown_date_names_it(store):
    r = call(store, "get_report", {"watch": "w1", "end_date": "2020-01-02"}, expect_error=True)
    assert r.is_error and "2020-01-02" in str(r.content[0].text)


def test_search_shape_case_insensitive_newest_first(store):
    rs = data(call(store, "search_claims", {"text": "ALPHA"}))
    want = {"claim_id", "text", "evidence", "source_url", "release_tag", "watch", "end_date"}
    assert rs and all(set(r) == want for r in rs)
    texts = [r["text"] for r in rs]
    assert set(texts) == {
        "Alpha one",
        "Alpha two",
        "Alpha newer",
        "Alpha three",
        "Beta alpha thing",
    }
    ends = [str(r["end_date"]) for r in rs]
    assert ends == sorted(ends, reverse=True)
    assert all(r["release_tag"] == "v1" and r["evidence"] for r in rs)


def test_search_watch_filter(store):
    rs = data(call(store, "search_claims", {"text": "alpha", "watch": "w2"}))
    assert [r["text"] for r in rs] == ["Beta alpha thing"]
    assert rs[0]["watch"] == "w2"


def test_search_excludes_unsupported_and_dropped(store):
    assert data(call(store, "search_claims", {"text": "Zzdropped"})) == []


def test_search_no_match_empty(store):
    assert data(call(store, "search_claims", {"text": "qqqqnomatch"})) == []


def test_search_unknown_watch_errors_naming_it(store):
    r = call(store, "search_claims", {"text": "a", "watch": "ghost-w"}, expect_error=True)
    # spec: unknown Watch returns tool error naming it (applies to search's watch arg by reading)
    assert r.is_error and "ghost-w" in str(r.content[0].text)


def test_search_capped_at_20(tmp_path):
    db = tmp_path / "s.sqlite"
    for i in range(25):
        seed(db, tmp_path / "r", "w1", "t", date(2026, 1, 10) + timedelta(i), [f"capme {i}"])
    rs = data(call(db, "search_claims", {"text": "capme"}))
    assert len(rs) == 20
    assert "capme 24" in rs[0]["text"]


def test_store_unchanged_after_every_tool(store):
    before = digest(store)
    call(store, "list_watches")
    call(store, "get_report", {"watch": "w1"})
    call(store, "search_claims", {"text": "alpha"})
    call(store, "get_report", {"watch": "zzz"}, expect_error=True)
    assert digest(store) == before
