import subprocess
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from research_agent.ports import Release, WebError
from research_agent.run import run_watch
from research_agent.watch import Watch, default_end_date, in_window, load_watch, window

ROOT = Path(__file__).resolve().parents[3]
S = datetime(2026, 11, 30, tzinfo=UTC)
E = datetime(2026, 12, 7, tzinfo=UTC)


def rel(tag="v1", at=datetime(2026, 12, 3, tzinfo=UTC), draft=False, pre=False, body="b"):
    return Release(
        tag=tag,
        url=f"https://github.com/o/r/releases/tag/{tag}",
        published_at=at,
        body=body,
        draft=draft,
        prerelease=pre,
    )


def watch_file(tmp_path, text):
    p = tmp_path / "w.toml"
    p.write_text(text)
    return p


BASE = 'name = "w1"\ntopic = "t"\nseeds = ["o/a", "o/b"]\n'


# ---- watch validation
def test_valid_watch_defaults(tmp_path):
    w = load_watch(watch_file(tmp_path, BASE))
    assert w.name == "w1" and w.seeds == ["o/a", "o/b"] and w.window_days == 7
    b = w.budget
    assert (b.searches, b.fetches, b.researcher_tokens, b.revisions) == (10, 30, 200000, 2)
    assert (b.discovery_searches, b.discovery_fetches) == (3, 8)


def test_budget_override(tmp_path):
    w = load_watch(watch_file(tmp_path, BASE + "[budget]\nsearches = 4\n"))
    assert w.budget.searches == 4 and w.budget.fetches == 30


@pytest.mark.parametrize(
    "text,field",
    [
        (BASE + "bogus = 1\n", "bogus"),
        ('name = "Bad Name"\ntopic = "t"\nseeds = ["o/a"]\n', "name"),
        ('name = "-bad"\ntopic = "t"\nseeds = ["o/a"]\n', "name"),
        ('name = "w"\ntopic = "t"\nseeds = ["noslash"]\n', "seeds"),
        ('name = "w"\ntopic = "t"\nseeds = ["o/a b"]\n', "seeds"),
        (BASE + "[budget]\nsearches = 2\ndiscovery_searches = 3\n", "discovery_searches"),
        (BASE + "[budget]\nfetches = 5\ndiscovery_fetches = 6\n", "discovery_fetches"),
        (BASE + "[budget]\nbogus = 1\n", "bogus"),
    ],
)
def test_invalid_watch_raises(tmp_path, text, field):
    with pytest.raises(Exception) as e:
        load_watch(watch_file(tmp_path, text))
    assert field in str(e.value)


def test_discovery_equal_to_total_ok(tmp_path):
    load_watch(watch_file(tmp_path, BASE + "[budget]\nsearches = 3\ndiscovery_searches = 3\n"))


def test_model_rejects_unknown():
    with pytest.raises(ValidationError):
        Watch(name="w", topic="t", seeds=["o/a"], nope=1)


def cli(*args, cwd):
    return subprocess.run(
        ["uv", "run", "--project", str(ROOT), "research-agent", *args],
        capture_output=True,
        text=True,
        cwd=cwd,
    )


@pytest.mark.parametrize(
    "text,field",
    [
        (BASE + "bogus = 1\n", "bogus"),
        ('name = "Bad"\ntopic = "t"\nseeds = ["o/a"]\n', "name"),
        ('name = "w"\ntopic = "t"\nseeds = ["x"]\n', "seeds"),
        (BASE + "[budget]\nsearches = 1\ndiscovery_searches = 3\n", "discovery_searches"),
    ],
)
def test_cli_invalid_watch_exits_nonzero_naming_field(tmp_path, text, field):
    r = cli("run", str(watch_file(tmp_path, text)), "--end-date", "2026-12-06", cwd=tmp_path)
    assert r.returncode != 0
    assert field in r.stdout + r.stderr
    assert not (tmp_path / "reports").exists()


# ---- window
def test_default_end_date_is_yesterday_utc():
    now = datetime(2026, 12, 9, 0, 30, tzinfo=UTC)
    assert default_end_date(now) == date(2026, 12, 8)


def test_window_bounds():
    assert window(date(2026, 12, 6), 7) == (S, E)


def test_in_window_boundaries():
    assert not in_window(rel(at=S), S, E)  # start exclusive
    assert in_window(rel(at=S + timedelta(seconds=1)), S, E)
    assert in_window(rel(at=E), S, E)  # end inclusive
    assert not in_window(rel(at=E + timedelta(seconds=1)), S, E)


def test_in_window_excludes_draft_and_prerelease():
    assert not in_window(rel(draft=True), S, E)
    assert not in_window(rel(pre=True), S, E)
    assert in_window(rel(), S, E)


# ---- run_watch with fakes
class FakeWeb:
    def __init__(self, releases):
        self.r, self.calls = releases, []

    def releases(self, seed, since):
        self.calls.append((seed, since))
        return self.r.get(seed, [])

    def fetch(self, url):
        raise AssertionError("no fetch expected")

    def search(self, q):
        raise AssertionError("no search expected")


class NoLLM:
    def chat(self, **kw):
        raise AssertionError("no LLM call expected")


def wk(seeds=("o/a", "o/b"), name="w1"):
    return Watch(name=name, topic="t", seeds=list(seeds))


def run(tmp_path, web, **kw):
    return run_watch(
        kw.pop("watch", wk()),
        llm=NoLLM(),
        web=web,
        reports_dir=tmp_path / "reports",
        end_date=date(2026, 12, 6),
        **kw,
    )


def test_seam1_two_seeds(tmp_path):
    web = FakeWeb(
        {
            "o/a": [
                rel("v2"),
                rel("v1-old", at=datetime(2026, 11, 1, tzinfo=UTC)),
                rel("v3-draft", draft=True),
                rel("v4-pre", pre=True),
            ],
            "o/b": [],
        }
    )
    res = run(tmp_path, web)
    path = tmp_path / "reports" / "w1" / "2026-12-06.md"
    assert path.exists() and res.report_path == path
    md = path.read_text()
    assert res.report_md == md
    assert md.startswith("# w1: week ending 2026-12-06")
    assert "## o/a\n### v2" in md
    assert "## o/b\nNo Releases this week." in md
    for bad in ("v1-old", "v3-draft", "v4-pre"):
        assert bad not in md
    assert "### Uncovered Releases\n- o/a v2" in md
    assert "### Cost\n- no model calls" in md
    assert "## Highlights" not in md
    assert md.find("## o/a") < md.find("## o/b")
    assert "## Found this week" in md and "Nothing found." in md
    assert md.find("## Found this week") < md.find("---")
    for h in ("### Dropped", "### Failed", "### Budget hit"):
        assert h not in md


def test_since_is_window_start(tmp_path):
    web = FakeWeb({})
    run(tmp_path, web)
    assert sorted(web.calls) == [("o/a", S), ("o/b", S)]


def test_window_days_respected(tmp_path):
    web = FakeWeb({})
    w = Watch(name="w1", topic="t", seeds=["o/a"], window_days=3)
    run(tmp_path, web, watch=w)
    assert web.calls[0][1] == E - timedelta(days=3)


def test_tag_verbatim(tmp_path):
    web = FakeWeb({"o/a": [rel("Release 1.0/rc_x*")]})
    md = run(tmp_path, web).report_md
    assert "### Release 1.0/rc_x*" in md
    assert "- o/a Release 1.0/rc_x*" in md


def test_rerun_overwrites_one_file(tmp_path):
    web = FakeWeb({"o/a": [rel("v1")]})
    run(tmp_path, web)
    run(tmp_path, web)
    files = list((tmp_path / "reports" / "w1").glob("*"))
    assert [f.name for f in files] == ["2026-12-06.md"]
    assert files[0].read_text().count("### v1") == 1


def test_default_end_date_used(tmp_path):
    web = FakeWeb({})
    res = run_watch(wk(("o/a",)), llm=NoLLM(), web=web, reports_dir=tmp_path / "reports")
    assert res.report_path.stem == default_end_date().isoformat()


# ---- github adapter
def gh_release(tag, at, **kw):
    return {
        "tag_name": tag,
        "html_url": f"https://github.com/o/r/releases/tag/{tag}",
        "published_at": at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "body": f"notes {tag}",
        "draft": False,
        "prerelease": False,
        **kw,
    }


def adapter(handler, token=None, **kw):
    from research_agent.web import GitHubWeb

    return GitHubWeb(token, transport=httpx.MockTransport(handler), sleep=lambda s: None, **kw)


def test_adapter_pages_until_older_than_since():
    since = datetime(2026, 11, 1, tzinfo=UTC)
    pages = {
        "1": [
            gh_release(f"v{i}", datetime(2026, 12, 1, tzinfo=UTC) - timedelta(days=i))
            for i in range(3)
        ],
        "2": [
            gh_release("v10", datetime(2026, 11, 10, tzinfo=UTC)),
            gh_release("old", datetime(2026, 10, 1, tzinfo=UTC)),
        ],
        "3": [gh_release("never", datetime(2026, 9, 1, tzinfo=UTC))],
    }
    seen = []

    def h(req):
        seen.append(req)
        page = req.url.params.get("page", "1")
        headers = {}
        if page != "3":
            nxt = req.url.copy_with(params={**dict(req.url.params), "page": str(int(page) + 1)})
            headers["link"] = f'<{nxt}>; rel="next"'
        return httpx.Response(200, json=pages[page], headers=headers)

    out = adapter(h).releases("o/r", since)
    tags = [r.tag for r in out]
    assert "v10" in tags and "v0" in tags
    assert all(r.published_at > since for r in out)
    assert len(seen) == 2  # stops once an older Release is reached
    assert all(r.url.params.get("per_page") == "100" for r in seen)
    assert all(
        r.url.host == "api.github.com" and "o/r" in r.url.path and "releases" in r.url.path
        for r in seen
    )


def test_adapter_returns_drafts_and_prereleases_unfiltered():
    at = datetime(2026, 12, 1, tzinfo=UTC)
    data = [gh_release("a", at, draft=True), gh_release("b", at, prerelease=True)]
    out = adapter(lambda r: httpx.Response(200, json=data)).releases(
        "o/r", datetime(2026, 1, 1, tzinfo=UTC)
    )
    assert [(r.tag, r.draft, r.prerelease) for r in out] == [("a", True, False), ("b", False, True)]
    assert out[0].body == "notes a" and out[0].published_at == at


def test_adapter_token_optional_and_sent_to_github_only():
    seen = []

    def h(req):
        seen.append(req)
        return httpx.Response(200, json=[])

    adapter(h).releases("o/r", S)
    assert "authorization" not in seen[0].headers
    seen.clear()
    adapter(h, token="sekret").releases("o/r", S)
    assert "sekret" in seen[0].headers["authorization"]
    assert seen[0].url.host == "api.github.com"


def test_adapter_token_not_sent_on_cross_host_link():
    seen = []

    def h(req):
        seen.append(req)
        if req.url.host == "api.github.com":
            return httpx.Response(
                200,
                json=[gh_release("a", datetime(2026, 12, 1, tzinfo=UTC))],
                headers={"link": '<https://evil.example/x?page=2>; rel="next"'},
            )
        return httpx.Response(200, json=[])

    try:
        adapter(h, token="sekret").releases("o/r", datetime(2026, 1, 1, tzinfo=UTC))
    except Exception:
        pass
    assert all(
        "sekret" not in str(r.headers.get("authorization", ""))
        for r in seen
        if r.url.host != "api.github.com"
    )


def test_adapter_rate_limit_wait_is_capped():
    sleeps = []
    far = int(datetime.now(UTC).timestamp()) + 86400
    n = {"i": 0}

    def h(req):
        n["i"] += 1
        if n["i"] == 1:
            return httpx.Response(
                403,
                json={"message": "rate limited"},
                headers={
                    "x-ratelimit-remaining": "0",
                    "x-ratelimit-reset": str(far),
                    "retry-after": "86400",
                },
            )
        return httpx.Response(200, json=[])

    from research_agent.web import GitHubWeb

    g = GitHubWeb(None, transport=httpx.MockTransport(h), sleep=sleeps.append)
    try:
        g.releases("o/r", S)
    except WebError:
        pass
    assert all(s <= 3600 for s in sleeps), sleeps


def test_adapter_fetch_search_not_implemented():
    g = adapter(lambda r: httpx.Response(200, json=[]))
    with pytest.raises(NotImplementedError):
        g.fetch("https://example.com")
    with pytest.raises(NotImplementedError):
        g.search("q")


def test_adapter_http_error_is_weberror():
    with pytest.raises(WebError):
        adapter(lambda r: httpx.Response(404, json={"message": "nf"})).releases("o/r", S)
