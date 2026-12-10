from datetime import UTC, date, datetime

from research_agent.claims import Verdict
from research_agent.ports import ChatResult, Release, ToolCall
from research_agent.run import run_watch
from research_agent.watch import Watch

SEED = "o/a"
BODY = "Added async support for checkpoints. Fixed a bug in the router."
EV = "Added async support for checkpoints"


def rel(tag, name=None, body=BODY):
    kw = {} if name is None else {"name": name}
    return Release(
        tag=tag,
        url=f"https://github.com/{SEED}/releases/tag/{tag}",
        published_at=datetime(2026, 12, 3, tzinfo=UTC),
        body=body,
        draft=False,
        prerelease=False,
        **kw,
    )


class Web:
    def __init__(self, releases):
        self.r = releases

    def releases(self, seed, since):
        return self.r.get(seed, [])

    def fetch(self, url):
        raise AssertionError("no fetch")

    def search(self, q):
        raise AssertionError("no search")


def res(text="", calls=()):
    return ChatResult(
        text=text,
        tool_calls=list(calls),
        parsed=None,
        model="m",
        input_tokens=1,
        output_tokens=1,
        est_cost_usd=None,
    )


class LLM:
    def __init__(self, claim):
        self.claim, self.n, self.critic_calls = claim, 0, 0

    def chat(self, *, branch, role, messages, tools=None, schema=None):
        if branch == "discovery":
            args = {"claims": []}
            return res(calls=[ToolCall(id="d", name="submit_claims", arguments=args)])
        if role == "critic":
            self.critic_calls += 1
            r = res()
            r.parsed = Verdict(verdict="supported", reason="ok")
            return r
        self.n += 1
        if self.n == 1:
            args = {"claims": [self.claim]}
            return res(calls=[ToolCall(id="c", name="submit_claims", arguments=args)])
        return res("done")


def claim(release_tag, source_tag, ev=EV):
    return {
        "id": None,
        "text": "the claim",
        "source_url": f"https://github.com/{SEED}/releases/tag/{source_tag}",
        "evidence": ev,
        "release_tag": release_tag,
    }


def go(tmp_path, releases, c):
    llm = LLM(c)
    w = Watch(name="w1", topic="t", seeds=[SEED])
    r = run_watch(
        w,
        llm=llm,
        web=Web({SEED: releases}),
        reports_dir=tmp_path / "r",
        end_date=date(2026, 12, 6),
    )
    return r, llm


def test_release_name_defaults_to_empty():
    assert rel("v1").name == ""


def test_title_claim_passes_and_is_stored_under_real_tag(tmp_path):
    title = "langgraph==1.2.25"
    r, llm = go(tmp_path, [rel("1.2.25", title)], claim(title, "1.2.25"))
    (c,) = [c for c in r.claims if c.branch == SEED]
    assert c.status == "supported"
    assert c.release_tag == "1.2.25"
    assert llm.critic_calls == 1
    assert "### 1.2.25\n- the claim (" in r.report_md
    assert f"### {title}" not in r.report_md
    assert r.uncovered == []


def test_exact_tag_still_works(tmp_path):
    r, _ = go(tmp_path, [rel("1.2.25", "langgraph==1.2.25")], claim("1.2.25", "1.2.25"))
    (c,) = [c for c in r.claims if c.branch == SEED]
    assert c.status == "supported" and c.release_tag == "1.2.25"
    assert r.uncovered == []


def test_tag_match_beats_title_match(tmp_path):
    rels = [rel("x", "y"), rel("y", "z")]
    r, _ = go(tmp_path, rels, claim("y", "y"))
    (c,) = [c for c in r.claims if c.branch == SEED]
    assert c.status == "supported" and c.release_tag == "y"
    assert r.uncovered == [(SEED, "x")]


def test_ambiguous_title_matches_neither(tmp_path):
    rels = [rel("a1", "same"), rel("a2", "same")]
    r, llm = go(tmp_path, rels, claim("same", "a1"))
    (c,) = [c for c in r.claims if c.branch == SEED]
    assert c.status != "supported"
    assert c.rejected_by == "guard"
    assert c.last_reason == "release tag not in window"
    assert llm.critic_calls == 0
    assert sorted(r.uncovered) == [(SEED, "a1"), (SEED, "a2")]


def test_empty_title_never_matches(tmp_path):
    r, llm = go(tmp_path, [rel("v1", "")], claim("", "v1"))
    (c,) = [c for c in r.claims if c.branch == SEED]
    assert c.status != "supported"
    assert c.rejected_by == "guard" and c.last_reason == "release tag not in window"
    assert llm.critic_calls == 0
    assert r.uncovered == [(SEED, "v1")]


def test_title_not_matching_anything_rejected(tmp_path):
    r, _ = go(tmp_path, [rel("1.2.25", "langgraph==1.2.25")], claim("nope", "1.2.25"))
    (c,) = [c for c in r.claims if c.branch == SEED]
    assert c.last_reason == "release tag not in window"
    assert r.uncovered == [(SEED, "1.2.25")]


def test_title_match_evidence_checked_against_that_releases_body(tmp_path):
    r, llm = go(
        tmp_path,
        [rel("1.2.25", "langgraph==1.2.25")],
        claim("langgraph==1.2.25", "1.2.25", ev="invented passage not in notes"),
    )
    (c,) = [c for c in r.claims if c.branch == SEED]
    assert c.status != "supported"
    assert c.rejected_by == "guard" and c.last_reason == "evidence not found in source"
    assert llm.critic_calls == 0
