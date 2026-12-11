"""Run seam for ADR-0019: the Critic marks Details, the Verdict rule rules, run_watch reports."""

import json

import pytest
from fakes import reply
from test_graph import ONE, claim, run, submit
from test_highlights import go, pick

from research_agent.claims import CriticReply, MarkedDetail


def details(*pairs):
    return reply(parsed=CriticReply(details=[MarkedDetail(detail=d, stated=s) for d, s in pairs]))


def raw(text):
    """What the real client does with a reply: validate it, leave `parsed` empty on failure."""
    try:
        return reply(text=text, parsed=CriticReply.model_validate_json(text))
    except ValueError:
        return reply(text=text)


def revised(text="Streaming works."):
    return submit(claim(text, "Added streaming support.", id="a/one-1"))


def drafted(text="Streaming works."):
    return submit(claim(text, "Added streaming support."))


def test_every_detail_stated_and_covered_reaches_the_report(tmp_path):
    script = {
        ("a/one", "researcher", 1): drafted("Adds v1.2 streaming."),
        ("a/one", "critic", 1): details(("adds streaming", True), ("in v1.2", True)),
    }
    res, _ = run(tmp_path, script, {"a/one": [ONE]})
    (c,) = res.claims
    assert c.status == "supported"
    assert c.checks[0].reason == "every Detail stated in Evidence: adds streaming; in v1.2"
    assert "- Adds v1.2 streaming. (" in res.report_md


def test_a_detail_not_stated_goes_back_in_the_revision_turn(tmp_path):
    script = {
        ("a/one", "researcher", 1): drafted("Streaming works for speed."),
        ("a/one", "researcher", 2): revised(),
        ("a/one", "critic", 1): details(("streaming works", True), ("for speed", False)),
        ("a/one", "critic", 2): details(("streaming works", True)),
    }
    res, llm = run(tmp_path, script, {"a/one": [ONE]})
    turn = llm.calls[2]["messages"][-1]["content"]
    assert "not stated in Evidence: for speed" in json.loads(turn.split("\n", 1)[1])[0]["reason"]
    assert res.claims[0].status == "supported"


def test_still_not_stated_after_the_last_revision_is_dropped_with_the_reason(tmp_path):
    again = revised("Streaming works for speed.")
    script = {
        ("a/one", "researcher", 1): drafted("Streaming works for speed."),
        ("a/one", "researcher", 2): again,
        ("a/one", "researcher", 3): again,
        **{
            ("a/one", "critic", n): details(("streaming works", True), ("for speed", False))
            for n in (1, 2, 3)
        },
    }
    res, _ = run(tmp_path, script, {"a/one": [ONE]})
    assert (
        "### Dropped\n- Streaming works for speed.: not stated in Evidence: for speed (critic)\n"
    ) in res.report_md


def test_an_uncovered_version_makes_it_partly_supported(tmp_path):
    script = {
        ("a/one", "researcher", 1): drafted("Streaming arrives in v1.2."),
        ("a/one", "critic", 1): details(("streaming arrives", True)),
    }
    res, _ = run(tmp_path, script, {"a/one": [ONE]})
    (c,) = res.claims
    assert c.checks[0].result == "partly_supported"
    assert c.checks[0].reason == "not checked: 1.2"


def test_no_details_is_unsupported(tmp_path):
    script = {
        ("a/one", "researcher", 1): drafted(),
        ("a/one", "critic", 1): details(),
    }
    res, _ = run(tmp_path, script, {"a/one": [ONE]})
    assert (res.claims[0].checks[0].result, res.claims[0].checks[0].reason) == (
        "unsupported",
        "critic returned no Details",
    )


@pytest.mark.parametrize(
    "critic_reply,reason",
    [
        (RuntimeError("boom"), "RuntimeError: boom"),
        (raw("not json"), "critic reply did not validate"),
        (raw('{"details": [{"detail": "streaming wo'), "critic reply did not validate"),
        (raw('{"details": [{"detail": "  ", "stated": true}]}'), "critic reply did not validate"),
    ],
)
def test_a_bad_critic_reply_is_unsupported_with_its_pinned_reason(tmp_path, critic_reply, reason):
    script = {
        ("a/one", "researcher", 1): drafted(),
        ("a/one", "critic", 1): critic_reply,
    }
    res, _ = run(tmp_path, script, {"a/one": [ONE]})
    assert (res.claims[0].checks[0].result, res.claims[0].checks[0].reason) == (
        "unsupported",
        reason,
    )


def test_a_summary_detail_not_stated_drops_the_summary_and_keeps_the_highlights(tmp_path):
    s = {
        ("merge", "researcher", 1): pick("a/one-1", "a/one-2", "a/one-3"),
        ("merge", "researcher", 2): reply("Three things changed."),
        ("merge", "critic", 1): details(("three things changed", True), ("for speed", False)),
    }
    res, _ = go(tmp_path, s)
    assert "## Highlights\n- Claim 1." in res.report_md
    assert "Three things changed." not in res.report_md
