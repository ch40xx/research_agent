from datetime import UTC, datetime

import httpx
import pytest

from research_agent import web as web_mod
from research_agent.ports import WebError
from research_agent.web import GitHubWeb

SINCE = datetime(2026, 1, 2, tzinfo=UTC)


def raw(tag, published, **kw):
    return {
        "tag_name": tag,
        "html_url": f"https://github.com/o/r/releases/tag/{tag}",
        "published_at": published,
        "created_at": "2026-01-01T00:00:00Z",
        "body": "notes",
        "draft": False,
        "prerelease": False,
    } | kw


def make(handler, **kw):
    return GitHubWeb(transport=httpx.MockTransport(handler), **kw)


def test_pages_with_per_page_100_until_a_release_not_after_since():
    seen = []

    def handler(req: httpx.Request):
        seen.append(req)
        if "page=2" in str(req.url):
            return httpx.Response(
                200, json=[raw("v2", "2026-01-03T00:00:00Z"), raw("old", "2026-01-02T00:00:00Z")]
            )
        nxt = '<https://api.github.com/repositories/1/releases?per_page=100&page=2>; rel="next"'
        return httpx.Response(200, json=[raw("v3", "2026-01-05T00:00:00Z")], headers={"link": nxt})

    got = make(handler).releases("o/r", SINCE)
    assert [r.tag for r in got] == ["v3", "v2"]
    assert seen[0].url.params["per_page"] == "100"
    assert len(seen) == 2


def test_stops_on_first_page_when_no_next_link():
    def handler(req):
        return httpx.Response(200, json=[raw("v1", "2026-01-05T00:00:00Z")])

    assert len(make(handler).releases("o/r", SINCE)) == 1


def test_draft_without_published_at_is_kept_as_unfiltered():
    def handler(req):
        return httpx.Response(
            200, json=[raw("d", None, draft=True, created_at="2026-01-05T00:00:00Z")]
        )

    got = make(handler).releases("o/r", SINCE)
    assert got[0].draft and got[0].published_at.year == 2026


def test_token_is_optional_and_sent_when_set(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    auth = []

    def handler(req):
        auth.append(req.headers.get("authorization"))
        return httpx.Response(200, json=[])

    make(handler).releases("o/r", SINCE)
    make(handler, token="tok").releases("o/r", SINCE)
    monkeypatch.setenv("GITHUB_TOKEN", "env")
    make(handler).releases("o/r", SINCE)
    assert auth == [None, "Bearer tok", "Bearer env"]


def test_rate_limit_wait_is_capped_then_retried():
    calls, sleeps = [], []

    def handler(req):
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(429, headers={"retry-after": "3600"})
        return httpx.Response(200, json=[])

    make(handler, sleep=sleeps.append).releases("o/r", SINCE)
    assert sleeps == [web_mod.MAX_WAIT_S] and len(calls) == 2


def test_http_failure_becomes_web_error():
    with pytest.raises(WebError) as e:
        make(lambda req: httpx.Response(404)).releases("o/r", SINCE)
    assert e.value.kind == "HTTPStatusError"


def test_refuses_a_next_link_off_the_api():
    def handler(req):
        return httpx.Response(
            200,
            json=[raw("v", "2026-01-05T00:00:00Z")],
            headers={"link": '<https://evil.example/x>; rel="next"'},
        )

    with pytest.raises(WebError, match="ForeignLink"):
        make(handler).releases("o/r", SINCE)


def test_fetch_and_search_not_implemented():
    w = make(lambda req: httpx.Response(200, json=[]))
    with pytest.raises(NotImplementedError):
        w.fetch("https://x")
    with pytest.raises(NotImplementedError):
        w.search("q")
