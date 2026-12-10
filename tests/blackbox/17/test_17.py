from datetime import UTC, date, datetime

from research_agent.agents import revision_turn
from research_agent.claims import Verdict
from research_agent.ports import ChatResult, Release, ToolCall
from research_agent.run import run_watch
from research_agent.watch import Watch

SEED = "o/a"
BODY = "Added async support for checkpoints. Fixed a bug in the router."
EV = "Added async support for checkpoints"
TAG_REASON = "release tag not in window"


def rel(tag, name):
    return Release(
        tag=tag,
        url=f"https://github.com/{SEED}/releases/tag/{tag}",
        published_at=datetime(2026, 12, 3, tzinfo=UTC),
        body=BODY,
        draft=False,
        prerelease=False,
        name=name,
    )


RELS = [rel("v0.25.0", "Zeta Title One"), rel("langchain-anthropic==1.7.12", "Quux Title Two")]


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


def claim(tag, ev=EV, source_tag="v0.25.0"):
    return {
        "id": None,
        "text": "the claim",
        "source_url": f"https://github.com/{SEED}/releases/tag/{source_tag}",
        "evidence": ev,
        "release_tag": tag,
    }


class LLM:
    """First researcher call submits `first`; later calls record messages and submit nothing."""

    def __init__(self, first):
        self.first = first
        self.calls = {}

    def chat(self, *, branch, role, messages, tools=None, schema=None):
        if role == "critic":
            r = res()
            r.parsed = Verdict(verdict="supported", reason="ok")
            return r
        self.calls.setdefault(branch, []).append([dict(m) for m in messages])
        n = len(self.calls[branch])
        if branch == "discovery":
            return res(calls=[ToolCall(id="d", name="submit_claims", arguments={"claims": []})])
        if n == 1:
            args = {"claims": [self.first]}
        else:
            args = {"claims": []}
        return res(calls=[ToolCall(id=f"c{n}", name="submit_claims", arguments=args)])


def go(tmp_path, first, rels=RELS):
    llm = LLM(first)
    w = Watch(name="w1", topic="t", seeds=[SEED])
    r = run_watch(
        w,
        llm=llm,
        web=Web({SEED: rels}),
        reports_dir=tmp_path / "r",
        end_date=date(2026, 12, 6),
    )
    return r, llm


def user_text(msgs):
    return "\n".join(str(m["content"]) for m in msgs if m.get("role") == "user")


def rejected(tmp_path, first):
    r, _ = go(tmp_path, first)
    (c,) = [c for c in r.claims if c.branch == SEED]
    return c


def test_e2e_tag_rejection_lists_all_tags_and_titles(tmp_path):
    _, llm = go(tmp_path, claim("v1.8.2"))
    calls = llm.calls[SEED]
    assert len(calls) >= 2
    text = user_text(calls[1])
    for rl in RELS:
        assert rl.tag in text and rl.name in text
    assert text.find(RELS[0].name) < text.find(RELS[1].name)


def test_e2e_evidence_rejection_does_not_list_tags(tmp_path):
    _, llm = go(tmp_path, claim("v0.25.0", ev="invented passage not in notes"))
    calls = llm.calls[SEED]
    assert len(calls) >= 2
    text = user_text(calls[1])
    assert "Zeta Title One" not in text and "Quux Title Two" not in text


def test_unit_tag_rejection_adds_block(tmp_path):
    c = rejected(tmp_path, claim("v1.8.2"))
    assert c.last_reason == TAG_REASON
    out = revision_turn([c], RELS)
    assert out["role"] == "user" and isinstance(out["content"], str)
    for rl in RELS:
        assert rl.tag in out["content"] and rl.name in out["content"]
    assert out["content"] != revision_turn([c])["content"]


def test_unit_no_releases_arg_unchanged_for_tag_rejection(tmp_path):
    c = rejected(tmp_path, claim("v1.8.2"))
    assert revision_turn([c], ()) == revision_turn([c])


def test_unit_non_tag_rejection_byte_identical(tmp_path):
    c = rejected(tmp_path, claim("v0.25.0", ev="invented passage not in notes"))
    assert c.last_reason != TAG_REASON
    assert revision_turn([c], RELS) == revision_turn([c])


def test_unit_mixed_round_lists_tags(tmp_path):
    t = rejected(tmp_path, claim("v1.8.2"))
    e = rejected(tmp_path, claim("v0.25.0", ev="invented passage not in notes"))
    out = revision_turn([e, t], RELS)
    for rl in RELS:
        assert rl.tag in out["content"] and rl.name in out["content"]


def test_unit_order_given_is_preserved(tmp_path):
    c = rejected(tmp_path, claim("v1.8.2"))
    a = revision_turn([c], RELS)["content"]
    b = revision_turn([c], list(reversed(RELS)))["content"]
    assert a.find(RELS[0].name) < a.find(RELS[1].name)
    assert b.find(RELS[1].name) < b.find(RELS[0].name)


def test_stored_reason_unchanged(tmp_path):
    c = rejected(tmp_path, claim("v1.8.2"))
    assert c.last_reason == TAG_REASON and c.rejected_by == "guard"
