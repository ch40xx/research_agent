import json
from datetime import UTC, date, datetime

import pytest

from research_agent.claims import Verdict
from research_agent.ports import ChatResult, Page, Release, ToolCall, WebError
from research_agent.run import run_watch
from research_agent.watch import Share, Watch, split_budget

BODY = "Added async support for checkpoints in v1. Fixed a bug in the router."
EV = "Added async support for checkpoints in v1"
MSG = "budget reached: submit your Claims now"


def rel(seed, tag="v1"):
    return Release(
        tag=tag,
        url=f"https://github.com/{seed}/releases/tag/{tag}",
        published_at=datetime(2026, 12, 3, tzinfo=UTC),
        body=BODY,
        draft=False,
        prerelease=False,
    )


class Web:
    def __init__(self, releases, fail=False):
        self.r, self.fail, self.fetches, self.searches = releases, fail, [], []

    def releases(self, seed, since):
        return self.r.get(seed, [])

    def fetch(self, url):
        self.fetches.append(url)
        if self.fail:
            raise WebError("boom", "x")
        return Page(url=url, final_url=url, text="page text")

    def search(self, q):
        self.searches.append(q)
        if self.fail:
            raise WebError("boom", "x")
        return ["https://ex.com/a"]


def res(text="", calls=(), cost=None):
    return ChatResult(
        text=text,
        tool_calls=list(calls),
        parsed=None,
        model="m",
        input_tokens=10,
        output_tokens=5,
        est_cost_usd=cost,
    )


def call(name, **args):
    return res(calls=[ToolCall(id="c", name=name, arguments=args)])


def search():
    return call("search", query="q")


def fetch():
    return call("fetch", url="https://ex.com/a")


def claim(tag="v1", seed="o/a"):
    return {
        "id": None,
        "text": f"claim-{tag}",
        "source_url": f"https://github.com/{seed}/releases/tag/{tag}",
        "evidence": EV,
        "release_tag": tag,
    }


def submit(*cs):
    return call("submit_claims", claims=list(cs))


class LLM:
    """script: list of researcher replies (last repeats), or callable(n) -> reply."""

    def __init__(self, script, critic=None, cost=None, discovery_down=False):
        self.discovery_down = discovery_down
        self.script, self.n, self.seen, self.calls = script, 0, [], []
        self.critic, self.cost = critic or (lambda k: "supported"), cost
        self.k = 0

    def chat(self, *, branch, role, messages, tools=None, schema=None):
        if branch == "discovery" and role == "researcher":
            if self.discovery_down:
                raise ConnectionError("down")
            # slice 09 added the branch; these older tests are about Seeds, so it finds nothing
            return res(calls=[ToolCall(id="d", name="submit_claims", arguments={"claims": []})])
        self.calls.append((branch, role))
        if role == "critic":
            self.k += 1
            r = res(cost=self.cost)
            r.parsed = Verdict(verdict=self.critic(self.k), reason="why")
            return r
        self.n += 1
        self.seen.append(json.dumps(messages, default=str))
        if callable(self.script):
            return self.script(self.n)
        return self.script[min(self.n, len(self.script)) - 1]


def go(tmp_path, llm, web, seeds=("o/a",), **budget):
    w = Watch(name="w1", topic="t", seeds=list(seeds), budget=budget)
    return run_watch(w, llm=llm, web=web, reports_dir=tmp_path / "r", end_date=date(2026, 12, 6))


B = {"discovery_searches": 0, "discovery_fetches": 0}


# ---- split_budget (direct)
def default_budget():
    return Watch(name="w", topic="t", seeds=["o/a"]).budget


def test_defaults():
    b = default_budget()
    assert (b.searches, b.fetches, b.researcher_tokens, b.revisions) == (10, 30, 200000, 2)
    assert (b.discovery_searches, b.discovery_fetches) == (3, 8)


def test_split_discovery_first_and_leftover_in_order():
    s = split_budget(default_budget(), ["o/a", "o/b", "o/c"])
    assert s["discovery"] == Share(3, 8, 50000)
    # 7 searches / 3 = 2 r1 ; 22 fetches / 3 = 7 r1 -> first Seed gets the extra unit
    assert s["o/a"] == Share(3, 8, 50000)
    assert s["o/b"] == Share(2, 7, 50000)
    assert s["o/c"] == Share(2, 7, 50000)
    assert set(s) == {"discovery", "o/a", "o/b", "o/c"}


def test_leftover_follows_given_order_not_alphabet():
    s = split_budget(default_budget(), ["o/z", "o/a"])
    # 7 searches / 2 = 3 r1 ; 22 fetches / 2 = 11 r0
    assert s["o/z"].searches == 4 and s["o/a"].searches == 3
    assert s["o/z"].fetches == 11 and s["o/a"].fetches == 11


def test_tokens_split_across_all_branches_rounded_down():
    s = split_budget(default_budget(), ["o/a", "o/b"])
    assert {v.tokens for v in s.values()} == {200000 // 3}


def test_no_seeds_only_discovery():
    s = split_budget(default_budget(), [])
    assert list(s) == ["discovery"]
    assert s["discovery"] == Share(3, 8, 200000)


def test_conserves_units():
    s = split_budget(default_budget(), ["a/a", "b/b", "c/c", "d/d"])
    assert sum(v.searches for v in s.values()) == 10
    assert sum(v.fetches for v in s.values()) == 30


def test_custom_budget_and_pure():
    w = Watch(
        name="w",
        topic="t",
        seeds=["o/a"],
        budget={"searches": 5, "fetches": 5, "discovery_searches": 1, "discovery_fetches": 2},
    )
    seeds = ["o/a", "o/b"]
    s = split_budget(w.budget, seeds)
    assert s["discovery"].searches == 1 and s["discovery"].fetches == 2
    assert (s["o/a"].searches, s["o/b"].searches) == (2, 2)
    assert (s["o/a"].fetches, s["o/b"].fetches) == (2, 1)
    assert split_budget(w.budget, seeds) == s and seeds == ["o/a", "o/b"]


# ---- seam: budget hit
def test_search_limit_hit_writes_report(tmp_path):
    web = Web({"o/a": [rel("o/a", "v1"), rel("o/a", "v2")]})
    llm = LLM([search(), search(), search(), submit(claim("v1"))])
    r = go(tmp_path, llm, web, searches=1, **B)
    assert len(web.searches) == 1
    assert any(MSG in m for m in llm.seen[2:])
    assert [(h.branch, h.limit) for h in r.budget_hits] == [("o/a", "searches")]
    assert r.report_path and r.report_path.exists() and "claim-v1" in r.report_md
    md = r.report_md
    assert "### Budget hit\n- o/a: searches" in md
    assert "### Uncovered Releases\n- o/a v2" in md
    assert [c.status for c in r.claims if c.text == "claim-v1"] == ["supported"]


def test_fetch_limit_hit(tmp_path):
    web = Web({"o/a": [rel("o/a")]})
    llm = LLM([fetch(), fetch(), fetch(), submit(claim())])
    r = go(tmp_path, llm, web, fetches=2, **B)
    assert len(web.fetches) == 2
    assert [(h.branch, h.limit) for h in r.budget_hits] == [("o/a", "fetches")]
    assert "### Budget hit\n- o/a: fetches" in r.report_md
    assert "claim-v1" in r.report_md


def test_failed_attempts_count(tmp_path):
    web = Web({"o/a": [rel("o/a")]}, fail=True)
    llm = LLM([search(), search(), submit(claim())])
    r = go(tmp_path, llm, web, searches=1, **B)
    assert len(web.searches) == 1
    assert [(h.branch, h.limit) for h in r.budget_hits] == [("o/a", "searches")]


def test_under_budget_no_hit_and_no_heading(tmp_path):
    web = Web({"o/a": [rel("o/a")]})
    llm = LLM([search(), submit(claim())])
    r = go(tmp_path, llm, web, searches=5, **B)
    assert r.budget_hits == []
    assert "### Budget hit" not in r.report_md


def test_old_20_tool_call_cap_removed(tmp_path):
    web = Web({"o/a": [rel("o/a")]})
    llm = LLM(lambda n: search() if n <= 25 else submit(claim()))
    r = go(tmp_path, llm, web, searches=30, fetches=30, **B)
    assert len(web.searches) == 25 and r.budget_hits == []
    assert "claim-v1" in r.report_md


def test_token_cap_stops_gathering(tmp_path):
    web = Web({"o/a": [rel("o/a")]})
    # one Seed + Discovery => share is half of 60 = 30; each call is 15 tokens
    llm = LLM(lambda n: search() if n <= 20 else submit(claim()))
    r = go(tmp_path, llm, web, researcher_tokens=60, searches=50, fetches=50, **B)
    assert [(h.branch, h.limit) for h in r.budget_hits] == [("o/a", "researcher_tokens")]
    assert len(web.searches) < 20
    assert r.report_path and "### Budget hit\n- o/a: researcher_tokens" in r.report_md


# ---- revisions
def test_revision_limit_drop_is_not_budget_hit(tmp_path):
    web = Web({"o/a": [rel("o/a")]})

    def rev(n):
        return submit(claim()) if n == 1 else submit({**claim(), "id": "o/a-1"})

    llm = LLM(rev, critic=lambda k: "unsupported")
    r = go(tmp_path, llm, web, **B)
    assert r.budget_hits == []
    assert "### Budget hit" not in r.report_md
    assert [c for c in r.claims if c.text == "claim-v1"][-1].status != "supported"
    assert sum(1 for b, ro in llm.calls if ro == "critic") <= 3


def test_revisions_after_hit_allowed_and_cannot_gather(tmp_path):
    web = Web({"o/a": [rel("o/a")]})
    script = [
        search(),
        search(),
        submit(claim()),
        fetch(),
        search(),
        submit({**claim(), "id": "o/a-1"}),
    ]
    llm = LLM(script, critic=lambda k: "unsupported" if k == 1 else "supported")
    r = go(tmp_path, llm, web, searches=1, **B)
    assert [(h.branch, h.limit) for h in r.budget_hits] == [("o/a", "searches")]
    assert len(web.searches) == 1, web.searches
    assert web.fetches == [], (web.fetches, llm.n)
    assert llm.n >= 4  # revision call happened after the hit
    assert "claim-v1" in r.report_md


# ---- usage and cost
def test_usage_records_and_cost_lines(tmp_path):
    web = Web({"o/a": [rel("o/a")]})
    llm = LLM([search(), submit(claim())])
    r = go(tmp_path, llm, web, searches=5, **B)
    ru = [u for u in r.usage if u.role == "researcher"]
    cu = [u for u in r.usage if u.role == "critic"]
    # o/a's two Researcher calls plus Discovery's one empty submit, 10 in / 5 out each
    assert sum(u.input_tokens for u in ru) == 30 and sum(u.output_tokens for u in ru) == 15
    assert cu and all(u.branch for u in r.usage)
    assert all(u.model == "m" and u.est_cost_usd is None for u in r.usage)
    ci, co = sum(u.input_tokens for u in cu), sum(u.output_tokens for u in cu)
    md = r.report_md
    assert "### Cost" in md
    assert "- researcher: m, 30 in / 15 out, n/a" in md
    assert f"- critic: m, {ci} in / {co} out, n/a" in md


def test_cost_known_price_not_na(tmp_path):
    web = Web({"o/a": [rel("o/a")]})
    llm = LLM([submit(claim())], cost=0.5)
    r = go(tmp_path, llm, web, **B)
    line = [x for x in r.report_md.splitlines() if x.startswith("- critic:")][0]
    assert "$" in line and "n/a" not in line


@pytest.mark.parametrize("bad", [{"discovery_searches": 11}, {"discovery_fetches": 31}])
def test_invalid_budget_rejected(bad):
    with pytest.raises(ValueError):
        Watch(name="w", topic="t", seeds=["o/a"], budget=bad)
