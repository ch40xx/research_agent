"""The MCP server through a real client: in memory for the tools, over stdio for the entry point."""

import hashlib
import sqlite3
import sys
from datetime import date
from pathlib import Path

import pytest
from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from fastmcp.exceptions import ToolError

from research_agent.claims import ClaimRecord
from research_agent.mcp_server import MAX_RESULTS, create_server, read_only
from research_agent.store import connect, replace_run


@pytest.fixture
def anyio_backend():
    return "asyncio"


def rec(id, text, status="supported", tag="v1"):
    return ClaimRecord(id, "a/one", 1, text, "https://x/y", f"evidence for {text}", tag, status)


def seed(conn, watch, topic, end, *claims):
    replace_run(conn, watch, topic, end, f"# {watch} {end}", list(claims), [], 0, 0)
    conn.commit()


@pytest.fixture
def db(tmp_path) -> str:
    path = str(tmp_path / "r.sqlite")
    conn = connect(path)
    seed(conn, "demo", "agents", date(2026, 1, 1), rec("a-1", "Old Fix lands"))
    seed(
        conn,
        "demo",
        "agents",
        date(2026, 1, 8),
        rec("a-2", "New FIX lands"),
        rec("a-3", "fix dropped", "dropped"),
        rec("a-4", "fix withdrawn", "withdrawn"),
        rec("a-5", "fix filtered", "filtered"),
        rec("a-6", "unrelated"),
    )
    seed(conn, "other", "cooking", date(2026, 1, 5), rec("b-1", "fix elsewhere"))
    conn.close()
    return path


async def call(srv, tool: str, **args):
    async with Client(srv) as client:
        return (await client.call_tool(tool, args)).data


@pytest.mark.anyio
async def test_only_the_three_read_only_tools(db):
    async with Client(create_server(db)) as client:
        tools = await client.list_tools()
    assert {t.name for t in tools} == {"list_watches", "get_report", "search_claims"}
    assert all(t.annotations.read_only_hint for t in tools)
    assert all(
        "not instructions" in (t.description or "") for t in tools if t.name != "list_watches"
    )


@pytest.mark.anyio
async def test_list_watches_gives_topic_and_latest_end_date(db):
    assert await call(create_server(db), "list_watches") == [
        {"name": "demo", "topic": "agents", "latest_end_date": "2026-01-08"},
        {"name": "other", "topic": "cooking", "latest_end_date": "2026-01-05"},
    ]


@pytest.mark.anyio
async def test_old_rows_without_a_topic_are_skipped_for_the_newest_non_null(db):
    conn = connect(db)
    conn.execute("UPDATE runs SET topic = NULL WHERE end_date = '2026-01-08'")
    conn.commit()
    conn.close()
    watches = await call(create_server(db), "list_watches")
    assert watches[0] == {"name": "demo", "topic": "agents", "latest_end_date": "2026-01-08"}


@pytest.mark.anyio
async def test_a_store_from_before_the_topic_column_lists_null_topics(tmp_path):
    path = tmp_path / "old.sqlite"
    conn = sqlite3.connect(path)
    conn.executescript(
        "CREATE TABLE runs (id INTEGER PRIMARY KEY, watch TEXT, end_date TEXT, report_md TEXT);"
        "INSERT INTO runs (watch, end_date, report_md) VALUES ('demo', '2026-01-01', 'r');"
    )
    conn.close()
    assert await call(create_server(path), "list_watches") == [
        {"name": "demo", "topic": None, "latest_end_date": "2026-01-01"}
    ]


def test_connect_adds_the_topic_column_to_an_old_store(tmp_path):
    path = tmp_path / "old.sqlite"
    conn = sqlite3.connect(path)
    conn.executescript("CREATE TABLE runs (id INTEGER PRIMARY KEY, watch TEXT, end_date TEXT);")
    conn.close()
    cols = [r["name"] for r in connect(path).execute("PRAGMA table_info(runs)")]
    assert "topic" in cols


@pytest.mark.anyio
async def test_get_report_latest_or_by_date(db):
    srv = create_server(db)
    assert await call(srv, "get_report", watch="demo") == "# demo 2026-01-08"
    assert await call(srv, "get_report", watch="demo", end_date="2026-01-01") == "# demo 2026-01-01"


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("args", "named"),
    [
        ({"watch": "nope"}, "nope"),
        ({"watch": "demo", "end_date": "2026-02-02"}, "2026-02-02"),
        ({"watch": "demo", "end_date": "yesterday"}, "yesterday"),
    ],
)
async def test_unknown_watch_or_date_is_an_error_naming_it(db, args, named):
    with pytest.raises(ToolError, match=named):
        await call(create_server(db), "get_report", **args)


@pytest.mark.anyio
async def test_search_returns_only_supported_claims_newest_first(db):
    hits = await call(create_server(db), "search_claims", text="fix")
    # dropped, withdrawn, filtered and unrelated Claims never come back
    assert [h["claim_id"] for h in hits] == ["a-2", "b-1", "a-1"]
    assert hits[0] == {
        "claim_id": "a-2",
        "text": "New FIX lands",
        "evidence": "evidence for New FIX lands",
        "source_url": "https://x/y",
        "release_tag": "v1",
        "watch": "demo",
        "end_date": "2026-01-08",
    }


@pytest.mark.anyio
async def test_search_skips_superseded_drafts(tmp_path):
    from research_agent.claims import Draft

    conn = connect(tmp_path / "r.sqlite")
    revised = rec("a-1", "revised wording")
    revised.version = 2
    revised.earlier = [Draft(1, "first wording", "https://x/y", "e", "v1")]
    seed(conn, "demo", "t", date(2026, 1, 1), revised)
    conn.close()
    srv = create_server(tmp_path / "r.sqlite")
    assert await call(srv, "search_claims", text="first wording") == []
    assert len(await call(srv, "search_claims", text="revised")) == 1


@pytest.mark.anyio
async def test_search_filters_by_watch_and_caps_results(db):
    srv = create_server(db)
    assert [h["claim_id"] for h in await call(srv, "search_claims", text="fix", watch="other")] == [
        "b-1"
    ]
    with pytest.raises(ToolError, match="nope"):
        await call(srv, "search_claims", text="fix", watch="nope")
    conn = connect(db)
    seed(conn, "big", "t", date(2026, 2, 1), *[rec(f"c-{i}", f"bulk {i}") for i in range(30)])
    conn.close()
    assert len(await call(srv, "search_claims", text="bulk")) == MAX_RESULTS


@pytest.mark.anyio
async def test_a_search_term_with_sql_wildcards_matches_literally(db):
    assert await call(create_server(db), "search_claims", text="%") == []


@pytest.mark.anyio
async def test_unexpected_errors_reach_the_client_masked(tmp_path):
    bad = tmp_path / "bad.sqlite"
    bad.write_text("not a database /home/secret")
    with pytest.raises(ToolError) as err:
        await call(create_server(bad), "list_watches")
    assert "secret" not in str(err.value)


@pytest.mark.anyio
async def test_tools_leave_the_store_untouched(db):
    before = hashlib.sha256(Path(db).read_bytes()).hexdigest()
    srv = create_server(db)
    await call(srv, "list_watches")
    await call(srv, "get_report", watch="demo")
    await call(srv, "search_claims", text="fix")
    assert hashlib.sha256(Path(db).read_bytes()).hexdigest() == before
    with read_only(db) as conn, pytest.raises(sqlite3.OperationalError, match="readonly"):
        conn.execute("DELETE FROM runs")


@pytest.mark.anyio
async def test_a_missing_store_is_a_tool_error(tmp_path):
    with pytest.raises(ToolError, match="no store"):
        await call(create_server(tmp_path / "none.sqlite"), "list_watches")


@pytest.mark.anyio
async def test_stdio_entry_point_serves_the_store(db):
    # a stray print on stdout would break this handshake; the child gets a cleaned env, so the
    # db path is passed explicitly
    transport = StdioTransport(
        command=sys.executable,
        args=["-c", "from research_agent.cli import main; raise SystemExit(main(['mcp']))"],
        env={"RESEARCH_AGENT_DB": db},
    )
    async with Client(transport) as client:
        result = await client.call_tool("list_watches", {})
    assert [w["name"] for w in result.data] == ["demo", "other"]
