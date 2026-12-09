import copy
import json
import sys
from datetime import date
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "02b"))
from test_02b import LLM, claim, rel, res, submit  # noqa: E402

from research_agent.guard import guard_reason  # noqa: E402
from research_agent.ports import Page, ToolCall, WebError  # noqa: E402
from research_agent.run import run_watch  # noqa: E402
from research_agent.watch import Watch  # noqa: E402
from research_agent.web import GitHubWeb  # noqa: E402

PUB = "93.184.216.34"
EVID = "Retries cut tail latency a lot."
PAGE_HTML = f"<html><body><h1>Why it matters</h1><p>{EVID}</p><script>evil()</script></body></html>"
R = "https://github.com/o/a/releases/tag/v1"
RELS = {"o/a": [rel("o/a")]}
URL = "https://ex.com/p"
HTML_HDR = {"content-type": "text/html"}


def web(handler, mapping=None, token=None, **kw):
    mapping = mapping or {}
    return GitHubWeb(
        token,
        transport=httpx.MockTransport(handler),
        resolve=lambda host: mapping.get(host, [PUB]),
        **kw,
    )


def html(req):
    return httpx.Response(200, text=PAGE_HTML, headers=HTML_HDR)


def kind(exc):
    return exc.value.kind


# ---- real adapter: fetch
def test_fetch_html_to_text():
    p = web(html).fetch("https://ex.com/a")
    assert isinstance(p, Page)
    assert p.url == "https://ex.com/a" and p.final_url == "https://ex.com/a"
    assert EVID in p.text and "<h1>" not in p.text and "evil()" not in p.text


def test_fetch_truncates():
    big = "<p>" + "word " * 5000 + "</p>"
    w = web(lambda r: httpx.Response(200, text=big, headers=HTML_HDR), fetch_max_chars=100)
    # clean_body appends a truncation marker, so exact <= max is not promised
    assert len(w.fetch("https://ex.com/a").text) < 200


@pytest.mark.parametrize(
    "ip", ["10.0.0.5", "192.168.1.1", "127.0.0.1", "169.254.169.254", "::1", "fe80::1"]
)
def test_private_addresses_refused(ip):
    called = []
    w = web(lambda r: called.append(r) or html(r), {"evil.test": [ip]})
    with pytest.raises(WebError) as e:
        w.fetch("http://evil.test/x")
    assert kind(e) == "PrivateAddress" and not called


def test_any_private_among_resolved_refused():
    called = []
    w = web(lambda r: called.append(r) or html(r), {"mix.test": [PUB, "10.0.0.1"]})
    with pytest.raises(WebError) as e:
        w.fetch("https://mix.test/")
    assert kind(e) == "PrivateAddress" and not called


@pytest.mark.parametrize(
    "url", ["ftp://ex.com/a", "file:///etc/passwd", "javascript:alert(1)", "not a url"]
)
def test_non_http_refused(url):
    called = []
    w = web(lambda r: called.append(r) or html(r))
    with pytest.raises(WebError) as e:
        w.fetch(url)
    assert kind(e) == "BadUrl" and not called


def test_resolve_failure():
    def bad(host):
        raise OSError("nxdomain")

    w = GitHubWeb(None, transport=httpx.MockTransport(html), resolve=bad)
    with pytest.raises(WebError) as e:
        w.fetch("https://nope.test/")
    assert kind(e) == "ResolveError"


def test_redirect_to_private_refused():
    def h(r):
        if r.url.host == "ex.com":
            return httpx.Response(302, headers={"location": "http://internal.test/secret"})
        return html(r)

    w = web(h, {"internal.test": ["10.1.2.3"]})
    with pytest.raises(WebError) as e:
        w.fetch("https://ex.com/a")
    assert kind(e) == "PrivateAddress"


def test_redirect_followed_and_final_url():
    def h(r):
        if r.url.path == "/a":
            return httpx.Response(301, headers={"location": "/b"})
        return html(r)

    p = web(h).fetch("https://ex.com/a")
    assert p.url == "https://ex.com/a" and p.final_url == "https://ex.com/b"
    assert EVID in p.text


def test_three_redirects_ok_four_refused():
    def chain(n):
        def h(r):
            i = int(r.url.path.strip("/") or 0)
            if i < n:
                return httpx.Response(302, headers={"location": f"/{i + 1}"})
            return html(r)

        return h

    assert EVID in web(chain(3)).fetch("https://ex.com/0").text
    with pytest.raises(WebError) as e:
        web(chain(4)).fetch("https://ex.com/0")
    assert kind(e) == "TooManyRedirects"


def test_redirect_loop_refused():
    w = web(lambda r: httpx.Response(302, headers={"location": str(r.url)}))
    with pytest.raises(WebError) as e:
        w.fetch("https://ex.com/a")
    assert kind(e) == "TooManyRedirects"


def test_redirect_to_non_http_refused():
    w = web(lambda r: httpx.Response(302, headers={"location": "file:///etc/passwd"}))
    with pytest.raises(WebError) as e:
        w.fetch("https://ex.com/a")
    assert kind(e) in ("BadUrl", "BadRedirect")


def test_github_token_never_sent_on_fetch():
    seen = []

    def h(r):
        seen.append(r)
        if r.url.path == "/a":
            return httpx.Response(302, headers={"location": "https://other.test/z"})
        return html(r)

    w = web(h, token="ghp_SECRET")
    w.fetch("https://github.com/a")
    w.fetch("https://api.github.com/a")
    w.fetch("https://ex.com/a")
    assert seen
    for r in seen:
        assert "ghp_SECRET" not in str(r.headers) and "ghp_SECRET" not in str(r.url)
        assert "authorization" not in r.headers


def test_http_error_becomes_weberror():
    w = web(lambda r: httpx.Response(404, text="nope"))
    with pytest.raises(WebError) as e:
        w.fetch("https://ex.com/gone")
    assert e.value.kind and isinstance(e.value.message, str)


def test_binary_content_unsupported():
    w = web(
        lambda r: httpx.Response(
            200, content=b"\x00\x01", headers={"content-type": "application/pdf"}
        )
    )
    with pytest.raises(WebError) as e:
        w.fetch("https://ex.com/x.pdf")
    assert kind(e) == "UnsupportedContent"


# ---- real adapter: search
def tavily(n=7):
    return {
        "results": [
            {"url": f"https://r{i}.test/p", "content": "SUMMARY-TEXT", "title": "t"}
            for i in range(n)
        ]
    }


def test_search_request_shape_and_urls_only(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-KEY")
    seen = []

    def h(r):
        seen.append(r)
        return httpx.Response(200, json=tavily())

    out = web(h).search("langgraph news")
    assert out == [f"https://r{i}.test/p" for i in range(5)]
    (r,) = seen
    assert r.method == "POST" and r.url.scheme == "https" and r.url.host == "api.tavily.com"
    assert "tvly-KEY" in r.headers.get("authorization", "") + r.content.decode()
    assert json.loads(r.content)["query"] == "langgraph news"


def test_search_github_token_not_sent(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "k")
    seen = []
    w = web(lambda r: seen.append(r) or httpx.Response(200, json=tavily(2)), token="ghp_SECRET")
    w.search("q")
    assert "ghp_SECRET" not in str(seen[0].headers) + seen[0].content.decode()


def test_search_no_key(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    called = []
    w = web(lambda r: called.append(r) or httpx.Response(200, json=tavily()))
    with pytest.raises(WebError) as e:
        w.search("q")
    assert kind(e) == "NoApiKey" and not called


def test_search_bad_json_is_weberror(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "k")
    with pytest.raises(WebError):
        web(lambda r: httpx.Response(200, text="<html>")).search("q")


# ---- guard
def test_guard_pages_matching():
    from research_agent.guard import url_key

    rels = [rel("o/a", "v1")]
    assert guard_reason(R, "Added async support for checkpoints", "v1", rels) is None
    no = guard_reason(URL, EVID, "v1", rels, {})
    assert no == "source not shown in this branch"
    pages = {url_key("https://ex.com/p/"): "Retries **cut** tail latency a lot."}
    assert guard_reason("https://ex.com/p#frag", EVID, "v1", rels, pages) is None
    assert guard_reason(URL, "never said this", "v1", rels, pages) == (
        "evidence not found in source"
    )
    assert guard_reason(URL, EVID, "v9", rels, pages) == "release tag not in window"


# ---- seam 1
class RLLM(LLM):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.seen = {}

    def chat(self, *, branch, role, messages, tools=None, schema=None):
        if role == "researcher":
            self.seen.setdefault(branch, []).append((copy.deepcopy(messages), tools))
        return super().chat(branch=branch, role=role, messages=messages, tools=tools, schema=schema)


def call(name, **args):
    return res(calls=[ToolCall(id="t" + name, name=name, arguments=args)])


class W:
    def __init__(self, pages=None, releases=None, final=None):
        self.pages = pages or {}
        self.final = final or {}
        self.r = releases or RELS
        self.fetched = []
        self.searched = []

    def releases(self, seed, since):
        return self.r.get(seed, [])

    def fetch(self, url):
        self.fetched.append(url)
        if url not in self.pages:
            raise WebError("HTTPStatusError", "404 for " + url)
        return Page(url, self.final.get(url, url), self.pages[url])

    def search(self, q):
        self.searched.append(q)
        return [URL]


def run(tmp_path, llm, w, seeds=("o/a",)):
    return run_watch(
        Watch(name="w1", topic="t", seeds=list(seeds)),
        llm=llm,
        web=w,
        reports_dir=tmp_path / "reports",
        end_date=date(2026, 12, 6),
    )


def linked(url=URL, tag="v1", ev=EVID):
    return claim("Why it matters", url=url, ev=ev, tag=tag)


def seq_llm(*turns):
    return RLLM(lambda b, n: turns[n - 1] if n <= len(turns) else res("done"))


def test_tools_offered(tmp_path):
    llm = RLLM(lambda b, n: res("done"))
    run(tmp_path, llm, W())
    names = {t.get("function", t).get("name") for t in llm.seen["o/a"][0][1]}
    assert {"submit_claims", "fetch", "search"} <= names


def test_fetched_page_claim_passes_guard(tmp_path):
    llm = seq_llm(call("fetch", url=URL), submit(linked()))
    w = W({URL: "Intro. " + EVID + " More."})
    c = run(tmp_path, llm, w).claims[0]
    assert c.status == "supported" and [k.by for k in c.checks] == ["critic"]
    assert w.fetched == [URL]


def test_final_url_and_fragment_count_as_shown(tmp_path):
    llm = seq_llm(call("fetch", url=URL), submit(linked(url="https://ex.com/final/#sec")))
    w = W({URL: EVID}, final={URL: "https://ex.com/final"})
    assert run(tmp_path, llm, w).claims[0].status == "supported"


def test_unfetched_url_rejected_without_critic(tmp_path):
    llm = seq_llm(submit(linked()))
    c = run(tmp_path, llm, W({URL: EVID})).claims[0]
    assert (c.checks[0].by, c.checks[0].result) == ("guard", "unsupported")
    assert c.checks[0].reason == "source not shown in this branch" and c.rejected_by == "guard"
    assert llm.n("critic") == 0


def test_evidence_not_in_page_rejected(tmp_path):
    llm = seq_llm(call("fetch", url=URL), submit(linked(ev="totally invented")))
    c = run(tmp_path, llm, W({URL: EVID})).claims[0]
    assert c.checks[0].reason == "evidence not found in source" and llm.n("critic") == 0


def test_tag_outside_window_rejected(tmp_path):
    llm = seq_llm(call("fetch", url=URL), submit(linked(tag="v9")))
    c = run(tmp_path, llm, W({URL: EVID})).claims[0]
    assert c.checks[0].reason == "release tag not in window" and llm.n("critic") == 0


def test_page_fetched_in_other_branch_not_shown(tmp_path):
    rels = {"o/a": [rel("o/a")], "o/b": [rel("o/b")]}

    def researcher(b, n):
        if b == "o/a":
            return call("fetch", url=URL) if n == 1 else res("done")
        bad = claim("X", url=URL, ev=EVID, tag="v1", seed="o/b")
        return submit(bad) if n == 1 else res("done")

    r = run(tmp_path, RLLM(researcher), W({URL: EVID}, releases=rels), seeds=("o/a", "o/b"))
    cb = [c for c in r.claims if c.branch == "o/b"][0]
    assert cb.checks[0].reason == "source not shown in this branch"


def test_broken_link_is_tool_error_branch_continues(tmp_path):
    llm = seq_llm(call("fetch", url="https://ex.com/dead"), submit(claim()))
    r = run(tmp_path, llm, W())
    assert r.failures == []
    assert r.claims[0].status == "supported"
    msgs = llm.seen["o/a"][1][0]
    tool_msgs = [m for m in msgs if m.get("role") == "tool"]
    assert tool_msgs and tool_msgs[-1]["content"].startswith("error: HTTPStatusError: ")


def test_search_result_urls_back_to_researcher(tmp_path):
    llm = seq_llm(call("search", query="q"), res("done"))
    w = W()
    run(tmp_path, llm, w)
    assert w.searched == ["q"]
    tool_msgs = [m for m in llm.seen["o/a"][1][0] if m.get("role") == "tool"]
    assert URL in tool_msgs[-1]["content"]


def test_search_result_url_not_shown_until_fetched(tmp_path):
    llm = seq_llm(call("search", query="q"), submit(linked()))
    c = run(tmp_path, llm, W({URL: EVID})).claims[0]
    assert c.checks[0].reason == "source not shown in this branch"


def test_tool_loop_stops_after_20_calls(tmp_path):
    llm = RLLM(lambda b, n: call("fetch", url=URL))
    w = W({URL: EVID})
    r = run(tmp_path, llm, w)
    assert len(w.fetched) == 20
    assert r.failures == []
