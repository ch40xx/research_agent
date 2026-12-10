import json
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


HOSTS = {
    "pub.example": ["93.184.216.34"],
    "api.github.com": ["140.82.112.5"],
    "loop.example": ["127.0.0.1"],
    "lan.example": ["10.1.2.3"],
    "meta.example": ["169.254.169.254"],
    "v6.example": ["::1"],
    "mapped.example": ["::ffff:127.0.0.1"],
    "mixed.example": ["93.184.216.34", "192.168.0.9"],
}


def fetcher(handler, **kw):
    kw.setdefault("resolve", lambda host: HOSTS[host])
    return make(handler, **kw)


def html_ok(req):
    return httpx.Response(
        200,
        headers={"content-type": "text/html; charset=utf-8"},
        text="<html><head><style>p{}</style></head><body><h1>Title</h1>"
        "<script>evil()</script><p>Why it <b>matters</b>.</p></body></html>",
    )


def test_fetch_turns_html_into_text_and_returns_both_urls():
    def handler(req):
        if req.url.path == "/old":
            return httpx.Response(301, headers={"location": "/new"})
        return html_ok(req)

    page = fetcher(handler).fetch("https://pub.example/old")
    assert page.url == "https://pub.example/old"
    assert page.final_url == "https://pub.example/new"
    assert page.text == "Title\nWhy it\nmatters\n."


def test_fetch_cuts_text_to_the_limit():
    page = fetcher(html_ok, fetch_max_chars=5).fetch("https://pub.example/a")
    assert page.text.startswith("Title")
    assert page.text.endswith("[... truncated ...]")


def test_fetch_max_chars_comes_from_the_environment(monkeypatch):
    monkeypatch.setenv("FETCH_MAX_CHARS", "5")
    assert fetcher(html_ok).fetch("https://pub.example/a").text.endswith("[... truncated ...]")


@pytest.mark.parametrize("host", ["loop.example", "lan.example", "meta.example", "v6.example"])
def test_fetch_refuses_non_public_addresses(host):
    def handler(req):
        raise AssertionError("must not connect")

    with pytest.raises(WebError) as exc:
        fetcher(handler).fetch(f"http://{host}/x")
    assert exc.value.kind == "PrivateAddress"


@pytest.mark.parametrize("host", ["mapped.example", "mixed.example"])
def test_fetch_refuses_when_any_resolved_address_is_private(host):
    with pytest.raises(WebError, match="PrivateAddress"):
        fetcher(html_ok).fetch(f"http://{host}/x")


@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://pub.example/x", "http:///x"])
def test_fetch_refuses_other_schemes(url):
    with pytest.raises(WebError, match="BadUrl"):
        fetcher(html_ok).fetch(url)


def test_redirect_to_a_private_address_is_refused():
    hits = []

    def handler(req):
        hits.append(req.url.host)
        return httpx.Response(302, headers={"location": "http://lan.example/secret"})

    with pytest.raises(WebError, match="PrivateAddress"):
        fetcher(handler).fetch("https://pub.example/a")
    assert hits == ["pub.example"]


def test_three_redirects_are_followed_a_fourth_is_refused():
    def handler(req):
        n = int(req.url.path.strip("/") or 0)
        if n < 3:
            return httpx.Response(301, headers={"location": f"/{n + 1}"})
        return html_ok(req)

    assert fetcher(handler).fetch("https://pub.example/0").final_url == "https://pub.example/3"

    def endless(req):
        return httpx.Response(301, headers={"location": f"/{int(req.url.path.strip('/')) + 1}"})

    with pytest.raises(WebError, match="TooManyRedirects"):
        fetcher(endless).fetch("https://pub.example/0")


def test_fetch_never_sends_the_github_token():
    seen = []

    def handler(req):
        seen.append(req)
        if req.url.path == "/start":
            return httpx.Response(302, headers={"location": "https://api.github.com/x"})
        return html_ok(req)

    fetcher(handler, token="ghp_secret").fetch("https://pub.example/start")
    assert len(seen) == 2
    assert all("authorization" not in r.headers for r in seen)


def test_fetch_errors_become_web_errors():
    with pytest.raises(WebError, match="HTTPStatusError"):
        fetcher(lambda req: httpx.Response(404)).fetch("https://pub.example/gone")

    def boom(req):
        raise httpx.ConnectTimeout("slow")

    with pytest.raises(WebError, match="ConnectTimeout"):
        fetcher(boom).fetch("https://pub.example/x")

    def dns_down(host):
        raise OSError("no such host")

    with pytest.raises(WebError, match="ResolveError"):
        fetcher(html_ok, resolve=dns_down).fetch("https://pub.example/x")


def test_fetch_refuses_binary_content():
    def handler(req):
        return httpx.Response(200, headers={"content-type": "application/pdf"}, content=b"%PDF")

    with pytest.raises(WebError, match="UnsupportedContent"):
        fetcher(handler).fetch("https://pub.example/a.pdf")


def test_search_posts_the_query_with_the_key_and_returns_five_urls_at_most(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-key")
    seen = []

    def handler(req):
        seen.append(req)
        results = [{"url": f"https://r{i}.example", "content": "x", "title": "t"} for i in range(8)]
        return httpx.Response(200, json={"results": results})

    urls = make(handler).search("langgraph release")
    assert urls == [f"https://r{i}.example" for i in range(5)]
    req = seen[0]
    assert (req.method, str(req.url)) == ("POST", "https://api.tavily.com/search")
    assert req.headers["authorization"] == "Bearer tvly-key"
    assert json.loads(req.content) == {"query": "langgraph release", "max_results": 5}


def test_search_without_a_key_is_a_web_error(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    with pytest.raises(WebError, match="NoApiKey"):
        make(lambda req: httpx.Response(200)).search("q")


def test_search_failures_are_web_errors(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "k")
    with pytest.raises(WebError, match="HTTPStatusError"):
        make(lambda req: httpx.Response(401)).search("q")
    with pytest.raises(WebError, match="KeyError"):
        make(lambda req: httpx.Response(200, json={})).search("q")
