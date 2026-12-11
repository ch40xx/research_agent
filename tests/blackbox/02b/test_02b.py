import json
import logging
import threading
from datetime import UTC, date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fakes import marked

from research_agent.claims import CriticReply
from research_agent.guard import evidence_found, normalise
from research_agent.ports import ChatResult, Release, ToolCall
from research_agent.run import run_watch
from research_agent.watch import Watch

BODY = (
    "Added **async** support for [checkpoints](http://x.io). "
    "Fixed a `bug` in the “router” – finally."
)
EV = "Added async support for checkpoints"


def rel(seed, tag="v1", body=BODY, at=datetime(2026, 12, 3, tzinfo=UTC)):
    return Release(
        tag=tag,
        url=f"https://github.com/{seed}/releases/tag/{tag}",
        published_at=at,
        body=body,
        draft=False,
        prerelease=False,
    )


class FakeWeb:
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
        input_tokens=10,
        output_tokens=5,
        est_cost_usd=None,
    )


def submit(*claims):
    return res(calls=[ToolCall(id="c1", name="submit_claims", arguments={"claims": list(claims)})])


def claim(text="Async checkpoints", url=None, ev=EV, tag="v1", seed="o/a"):
    return {
        "id": None,
        "text": text,
        "source_url": url or f"https://github.com/{seed}/releases/tag/{tag}",
        "evidence": ev,
        "release_tag": tag,
    }


class LLM:
    def __init__(self, researcher, critic=None):
        self.researcher = researcher
        self.critic = critic or (lambda m: marked("supported", "ok", m))
        self.calls = []
        self.turns = {}

    def chat(self, *, branch, role, messages, tools=None, schema=None):
        if branch == "discovery" and role == "researcher":
            # slice 09 added the branch; these older tests are about Seeds, so it finds nothing
            return res(calls=[ToolCall(id="d", name="submit_claims", arguments={"claims": []})])
        self.calls.append((branch, role, messages, tools, schema))
        if role == "critic":
            v = self.critic(messages)
            r = res()
            r.parsed = v
            return r
        n = self.turns[branch] = self.turns.get(branch, 0) + 1
        return self.researcher(branch, n)

    def n(self, role, branch=None):
        return sum(1 for c in self.calls if c[1] == role and branch in (None, c[0]))


def once(*claims):
    # submit on turn 1; later turns reply with no tool call (ends drafting either way)
    return lambda b, n: submit(*claims) if n == 1 else res("done")


def go(tmp_path, llm, releases, seeds=("o/a",)):
    w = Watch(name="w1", topic="t", seeds=list(seeds))
    return run_watch(
        w,
        llm=llm,
        web=FakeWeb(releases),
        reports_dir=tmp_path / "reports",
        end_date=date(2026, 12, 6),
    )


def body_of(r):
    return r.report_md.split("\n---\n")[0]


def section(md, tag):
    start = md.index(f"### {tag}")
    rest = md[start + 1 :]
    ends = [rest.find(m) for m in ("\n### ", "\n## ", "\n---") if rest.find(m) >= 0]
    return md[start : start + 1 + (min(ends) if ends else len(rest))]


# ---- supported renders
def test_supported_claim_renders_under_tag(tmp_path):
    r = go(tmp_path, LLM(once(claim())), {"o/a": [rel("o/a")]})
    md = r.report_md
    line = "- Async checkpoints ([source](https://github.com/o/a/releases/tag/v1))"
    assert f"## o/a\n### v1\n{line}" in md
    c = r.claims[0]
    assert (c.id, c.branch, c.status, c.release_tag) == ("o/a-1", "o/a", "supported", "v1")
    assert c.version == 1 and c.evidence == EV
    assert [(k.by, k.result) for k in c.checks] == [("critic", "supported")]
    assert (tmp_path / "reports" / "w1" / "2026-12-06.md").read_text() == md


def test_claim_under_its_own_tag(tmp_path):
    rels = {"o/a": [rel("o/a", "v1"), rel("o/a", "v2", body="Other **thing** shipped")]}
    llm = LLM(once(claim("A", tag="v1"), claim("B", tag="v2", ev="Other thing shipped")))
    md = go(tmp_path, llm, rels).report_md
    assert "- A (" in section(md, "v1") and "- B (" not in section(md, "v1")
    assert "- B (" in section(md, "v2") and "- A (" not in section(md, "v2")


def test_ids_assigned_in_order(tmp_path):
    r = go(tmp_path, LLM(once(claim("A"), claim("B"))), {"o/a": [rel("o/a")]})
    assert [c.id for c in r.claims] == ["o/a-1", "o/a-2"]


def test_release_url_variants_count_as_shown(tmp_path):
    llm = LLM(
        once(
            claim("A", url="https://github.com/o/a/releases/tag/v1/"),
            claim("B", url="https://github.com/o/a/releases/tag/v1#notes"),
        )
    )
    r = go(tmp_path, llm, {"o/a": [rel("o/a")]})
    assert [c.status for c in r.claims] == ["supported", "supported"]


def test_evidence_matched_with_normalisation(tmp_path):
    llm = LLM(once(claim(ev='fixed a bug in the "router" - finally')))
    r = go(tmp_path, llm, {"o/a": [rel("o/a")]})
    assert r.claims[0].status == "supported"


# ---- researcher inputs
def test_researcher_sees_notes_and_submit_tool(tmp_path):
    llm = LLM(once(claim()))
    go(tmp_path, llm, {"o/a": [rel("o/a", body="UNIQUE-NOTES-TEXT here")]})
    b, role, msgs, tools, _ = llm.calls[0]
    assert (b, role) == ("o/a", "researcher")
    assert "UNIQUE-NOTES-TEXT" in json.dumps(msgs)
    assert "submit_claims" in json.dumps(tools)


# ---- guard
@pytest.mark.parametrize(
    "kw,reason",
    [
        ({"ev": "totally invented sentence"}, "evidence not found in source"),
        ({"url": "https://example.com/other"}, "source not shown in this branch"),
        ({"tag": "v9"}, "release tag not in window"),
    ],
)
def test_guard_rejects_without_critic(tmp_path, kw, reason):
    llm = LLM(once(claim("Bad", **kw)))
    r = go(tmp_path, llm, {"o/a": [rel("o/a")]})
    assert llm.n("critic") == 0
    c = r.claims[0]
    assert c.rejected_by == "guard" and c.last_reason == reason
    assert [(k.by, k.result, k.reason) for k in c.checks] == [("guard", "unsupported", reason)]
    assert c.status != "supported"
    assert "Bad" not in body_of(r)


def test_guard_page_from_other_branch_not_shown(tmp_path):
    other = "https://github.com/o/b/releases/tag/v1"

    def researcher(b, n):
        if n > 1:
            return res("d")
        return submit(claim("X", url=other)) if b == "o/a" else submit(claim("Y", seed="o/b"))

    rels = {"o/a": [rel("o/a")], "o/b": [rel("o/b")]}
    r = go(tmp_path, LLM(researcher), rels, seeds=("o/a", "o/b"))
    x = [c for c in r.claims if c.text == "X"][0]
    assert x.branch == "o/a" and x.rejected_by == "guard"
    assert x.last_reason == "source not shown in this branch"


def test_guard_log_line(tmp_path, caplog):
    caplog.set_level(logging.INFO)
    go(tmp_path, LLM(once(claim("A"), claim("B", ev="nope"))), {"o/a": [rel("o/a")]})
    recs = [r for r in caplog.records if r.name == "research_agent.guard.o/a"]
    assert any("guard_rejected=1 of 2" in r.getMessage() for r in recs)


# ---- critic
def test_critic_error_is_unsupported(tmp_path):
    def boom(m):
        raise RuntimeError("kaboom")

    r = go(tmp_path, LLM(once(claim()), boom), {"o/a": [rel("o/a")]})
    c = r.claims[0]
    assert c.status != "supported" and c.rejected_by == "critic"
    assert "kaboom" in c.last_reason
    assert [(k.by, k.result) for k in c.checks] == [("critic", "unsupported")]
    assert "Async checkpoints" not in body_of(r)
    assert r.failures == []


def test_critic_invalid_reply_is_unsupported(tmp_path):
    class L(LLM):
        def chat(self, **kw):
            if kw["role"] == "critic":
                return res()  # parsed None: reply did not validate
            return super().chat(**kw)

    r = go(tmp_path, L(once(claim())), {"o/a": [rel("o/a")]})
    c = r.claims[0]
    assert c.status != "supported" and c.checks[-1].result == "unsupported"
    assert c.checks[-1].reason


@pytest.mark.parametrize("v", ["partly_supported", "unsupported"])
def test_non_supported_verdicts_not_rendered(tmp_path, v):
    llm = LLM(once(claim()), lambda m: marked(v, "because why", m))
    r = go(tmp_path, llm, {"o/a": [rel("o/a")]})
    c = r.claims[0]
    assert c.status != "supported" and c.last_reason == "not stated in Evidence: because why"
    assert c.checks[0].result == v and c.checks[0].by == "critic"
    assert "Async checkpoints" not in body_of(r)


def test_critic_gets_claim_and_evidence_uses_schema(tmp_path):
    llm = LLM(once(claim("CLAIM-TXT")))
    go(tmp_path, llm, {"o/a": [rel("o/a")]})
    _, _, msgs, _, schema = [c for c in llm.calls if c[1] == "critic"][0]
    s = json.dumps(msgs)
    assert "CLAIM-TXT" in s and EV in s
    assert schema is CriticReply


# ---- researcher loop
def test_no_tool_call_one_reminder_then_end(tmp_path):
    llm = LLM(lambda b, n: res("nothing to say"))
    r = go(tmp_path, llm, {"o/a": [rel("o/a")]})
    assert llm.n("researcher", "o/a") == 2
    assert r.claims == [] and r.failures == []
    assert r.report_md


def test_researcher_error_fails_branch_others_report(tmp_path):
    class Boom(Exception):
        pass

    def researcher(b, n):
        if b == "o/a":
            raise Boom("x")
        return submit(claim("Fine", seed="o/b")) if n == 1 else res("d")

    rels = {"o/a": [rel("o/a")], "o/b": [rel("o/b")]}
    r = go(tmp_path, LLM(researcher), rels, seeds=("o/a", "o/b"))
    assert [(f.branch, f.kind) for f in r.failures] == [("o/a", "Boom")]
    assert "- Fine (" in r.report_md
    assert "### Failed\n- o/a: Boom" in r.report_md


# ---- fan-out and merge
def test_two_seeds_both_report(tmp_path):
    def researcher(b, n):
        return submit(claim(f"claim-{b}", seed=b)) if n == 1 else res("d")

    rels = {"o/a": [rel("o/a")], "o/b": [rel("o/b")]}
    r = go(tmp_path, LLM(researcher), rels, seeds=("o/a", "o/b"))
    md = r.report_md
    assert md.index("## o/a") < md.index("claim-o/a") < md.index("## o/b") < md.index("claim-o/b")
    assert {c.id for c in r.claims} == {"o/a-1", "o/b-1"}


def test_seed_without_releases_gets_no_branch(tmp_path):
    llm = LLM(once(claim()))
    go(tmp_path, llm, {"o/a": [rel("o/a")]}, seeds=("o/a", "o/b"))
    assert {c[0] for c in llm.calls} == {"o/a"}


def test_usage_and_cost_footer(tmp_path):
    r = go(tmp_path, LLM(once(claim())), {"o/a": [rel("o/a")]})
    assert {u.role for u in r.usage} == {"researcher", "critic"}
    assert "### Cost" in r.report_md and "- researcher: m," in r.report_md
    assert "- critic: m," in r.report_md and "n/a" in r.report_md


# ---- guard pure functions
@pytest.mark.parametrize(
    "src,out",
    [
        ("ＡＢＣ", "abc"),
        ("It‘s ’ ‚ ‛ ′", "it's ' ' ' '"),
        ("“a” „b“", '"a" "b"'),
        ("a–b—c‒d−e", "a-b-c-d-e"),
        ("see [the docs](http://x.io/a) now", "see the docs now"),
        ("**bold** _it_ `code`", "bold it code"),
        ("# Head\n> quote\ntext", "head quote text"),
        ("a   b\n\t c", "a b c"),
    ],
)
def test_normalise(src, out):
    assert normalise(src) == out


def test_normalise_mid_line_hash_gt_kept():
    assert normalise("a # b > c") == "a # b > c"


def test_evidence_found():
    text = "## Notes\n\nAdded **async** support – for [x](http://y)."
    assert evidence_found("added ASYNC support - for x", text)
    assert not evidence_found("added sync support", text)


# ---- malformed tool-call JSON through the real client
def test_malformed_tool_json_does_not_raise(monkeypatch):
    from research_agent.llm import client as C

    msg = {
        "role": "assistant",
        "content": "hmm",
        "tool_calls": [
            {
                "id": "c",
                "type": "function",
                "function": {"name": "submit_claims", "arguments": "{not json"},
            }
        ],
    }
    body = {
        "id": "x",
        "object": "chat.completion",
        "created": 0,
        "model": "m",
        "choices": [{"index": 0, "finish_reason": "stop", "message": msg}],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
    }

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            self.rfile.read(int(self.headers.get("content-length", 0)))
            d = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(d)))
            self.end_headers()
            self.wfile.write(d)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        monkeypatch.setenv("RESEARCHER_BASE_URL", f"http://127.0.0.1:{srv.server_address[1]}/v1")
        monkeypatch.setenv("RESEARCHER_API_KEY", "k")
        r = C.client_for("researcher").chat([{"role": "user", "content": "hi"}], tools=[])
        assert r.tool_calls == []
    finally:
        srv.shutdown()
