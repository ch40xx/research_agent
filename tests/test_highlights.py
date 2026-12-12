from datetime import date

import pytest
from fakes import FakeLLM, FakeWeb, release, reply

from research_agent.claims import Verdict
from research_agent.highlights import Selection, sentence_count
from research_agent.ports import ToolCall
from research_agent.run import run_watch
from research_agent.watch import Watch

END = date(2026, 1, 8)
# digits in the body so each Claim's number is stated by its Evidence (number pre-check)
BODY = "One 1.\nTwo 2.\nThree 3.\nFour 4."
REL = release("v1", "2026-01-06T00:00:00", body=BODY)
W = Watch(name="demo", topic="t", seeds=["a/one"])


def ok():
    return reply(parsed=Verdict(verdict="supported", reason="ok"))


def script(n=4, *extra):
    claims = [
        {"text": f"Claim {i}.", "source_url": REL.url, "evidence": w, "release_tag": "v1"}
        for i, w in zip(range(1, n + 1), ["One 1.", "Two 2.", "Three 3.", "Four 4."], strict=False)
    ]
    s = {
        ("a/one", "researcher", 1): reply(
            tool_calls=[ToolCall("t", "submit_claims", {"claims": claims})]
        )
    }
    s |= {("a/one", "critic", i): ok() for i in range(1, n + 1)}
    return s


def pick(*ids):
    return reply(parsed=Selection(ids=list(ids)))


def go(tmp_path, s, n=4):
    llm = FakeLLM(script(n) | s)
    return run_watch(
        W, llm=llm, web=FakeWeb({"a/one": [REL]}), reports_dir=tmp_path, end_date=END
    ), llm


def merge_keys(llm):
    return [c["key"] for c in llm.calls if c["key"][0] == "merge"]


def test_picked_ids_render_in_picked_order_with_checked_summary(tmp_path):
    s = {
        ("merge", "researcher", 1): pick("a/one-3", "a/one-1", "a/one-4"),
        ("merge", "researcher", 2): reply("Three things changed. They matter."),
        ("merge", "critic", 1): ok(),
    }
    res, llm = go(tmp_path, s)
    top = res.report_md.split("## a/one")[0]
    assert top == (
        "# demo: week ending 2026-01-08\n\n## Highlights\n"
        f"- Claim 3. ([source]({REL.url}))\n- Claim 1. ([source]({REL.url}))\n"
        f"- Claim 4. ([source]({REL.url}))\n\nThree things changed. They matter.\n\n"
    )
    # the Critic is shown the three Claim texts as Evidence, and the summary as the Claim
    assert '"Claim 3.\\nClaim 1.\\nClaim 4."' in llm.calls[-1]["messages"][1]["content"]
    assert sorted(u.branch for u in res.usage).count("merge") == 3


@pytest.mark.parametrize(
    "ids",
    [("a/one-1", "a/one-1", "a/one-2"), ("a/one-1", "a/one-2", "nope"), ("a/one-1", "a/one-2")],
)
def test_invalid_or_duplicate_ids_mean_no_highlights(tmp_path, ids):
    res, llm = go(tmp_path, {("merge", "researcher", 1): pick(*ids)})
    assert "Highlights" not in res.report_md
    assert merge_keys(llm) == [("merge", "researcher", 1)]


def test_dropped_claim_id_is_invalid(tmp_path):
    s = script(4)
    s[("a/one", "critic", 4)] = reply(parsed=Verdict(verdict="unsupported", reason="no"))
    # an empty resubmit withdraws the rejected Claim
    s[("a/one", "researcher", 2)] = reply(
        tool_calls=[ToolCall("t", "submit_claims", {"claims": []})]
    )
    llm = FakeLLM(s | {("merge", "researcher", 1): pick("a/one-1", "a/one-2", "a/one-4")})
    res = run_watch(W, llm=llm, web=FakeWeb({"a/one": [REL]}), reports_dir=tmp_path, end_date=END)
    assert "Highlights" not in res.report_md


def test_fewer_than_three_supported_makes_no_selection_call(tmp_path):
    res, llm = go(tmp_path, {}, n=2)
    assert "Highlights" not in res.report_md
    assert merge_keys(llm) == []


def test_selection_error_means_no_highlights(tmp_path):
    res, _ = go(tmp_path, {("merge", "researcher", 1): RuntimeError("down")})
    assert "Highlights" not in res.report_md


@pytest.mark.parametrize("summary_reply", ["One. Two. Three.", "", RuntimeError("down")])
def test_bad_summary_is_left_out_but_claims_stay(tmp_path, summary_reply):
    s = {
        ("merge", "researcher", 1): pick("a/one-1", "a/one-2", "a/one-3"),
        ("merge", "researcher", 2): summary_reply
        if isinstance(summary_reply, Exception)
        else reply(summary_reply),
    }
    res, llm = go(tmp_path, s)
    assert "## Highlights\n- Claim 1." in res.report_md
    assert "One. Two." not in res.report_md and ("merge", "critic", 1) not in merge_keys(llm)


@pytest.mark.parametrize(
    "critic", [reply(parsed=Verdict(verdict="partly_supported", reason="x")), RuntimeError("down")]
)
def test_summary_failing_the_critic_is_left_out(tmp_path, critic):
    s = {
        ("merge", "researcher", 1): pick("a/one-1", "a/one-2", "a/one-3"),
        ("merge", "researcher", 2): reply("Nonsense."),
        ("merge", "critic", 1): critic,
    }
    res, _ = go(tmp_path, s)
    assert "## Highlights\n- Claim 1." in res.report_md and "Nonsense." not in res.report_md


@pytest.mark.parametrize(
    "text,n",
    [("A. B.", 2), ("A. B. C.", 3), ("Wait?! Yes", 2), ("v1.2 is out", 1), ("a.b. c!", 2), ("", 0)],
)
def test_sentence_count(text, n):
    assert sentence_count(text) == n
