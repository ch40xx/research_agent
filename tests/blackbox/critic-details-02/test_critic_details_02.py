"""Slice 02: the run's Critic marks Details (spec: Contracts, Testing Decisions > Run seam)."""

import json
import sys
from pathlib import Path

import pytest

BB = Path(__file__).parent.parent
sys.path.insert(0, str(BB / "02b"))
sys.path.insert(0, str(BB / "03"))
sys.path.insert(0, str(BB / "08"))
import test_08  # noqa: E402
from test_02b import LLM, claim, go, res  # noqa: E402
from test_03 import RELS, body, footer, rev, script, submit  # noqa: E402

from research_agent.agents import CRITIC_SYSTEM, critic_messages  # noqa: E402
from research_agent.claims import CriticReply, MarkedDetail  # noqa: E402


def reply(*pairs: tuple[str, bool]) -> CriticReply:
    return CriticReply(details=[MarkedDetail(detail=t, stated=s) for t, s in pairs])


class RawLLM(LLM):
    """Critic callable may return a ChatResult (raw text, parsed=None) or raise."""

    def chat(self, *, branch, role, messages, tools=None, schema=None):
        if role == "critic" and branch != "discovery":
            out = self.critic(messages)
            self.calls.append((branch, role, messages, tools, schema))
            if isinstance(out, Exception):
                raise out
            if isinstance(out, str):
                return res(out)
            r = res()
            r.parsed = out
            return r
        return super().chat(branch=branch, role=role, messages=messages, tools=tools, schema=schema)


def seq(*items):
    it = iter(items)
    return lambda m: next(it)


def run(tmp_path, critic, first=None, revisions=2, suffix=""):
    turns = [submit(first or claim())] + [
        submit(rev(text=f"Rev{chr(97 + i)}{suffix}")) for i in range(revisions)
    ]
    llm = RawLLM(script(*turns), critic)
    return go(tmp_path, llm, RELS), llm


def one(r):
    (c,) = r.claims
    return c


# ---- contract surface


def test_system_prompt_is_str_with_data_not_instructions_line():
    assert isinstance(CRITIC_SYSTEM, str) and CRITIC_SYSTEM.strip()
    low = CRITIC_SYSTEM.lower()
    assert "instruction" in low and "json" in low


def test_critic_messages_carry_claim_and_evidence_as_json():
    msgs = critic_messages("the claim X", "the evidence Y")
    payload = json.loads(msgs[-1]["content"])
    assert payload["claim"] == "the claim X"


def test_schema_sent_is_critic_reply(tmp_path):
    r, llm = run(tmp_path, lambda m: reply(("adds async", True)))
    assert one(r).status == "supported"
    schemas = [c[4] for c in llm.calls if c[1] == "critic"]
    assert schemas == [CriticReply]


# ---- verdict via marks


def test_all_stated_reaches_report(tmp_path):
    r, llm = run(tmp_path, lambda m: reply(("adds async checkpoints", True), ("in router", True)))
    c = one(r)
    assert c.status == "supported" and c.version == 1
    assert "- Async checkpoints (" in body(r.report_md)
    assert llm.n("critic") == 1


def test_not_stated_detail_revision_turn_carries_reason(tmp_path):
    critic = seq(reply(("adds async", True), ("because speed", False)), reply(("adds async", True)))
    r, llm = run(tmp_path, critic, revisions=1)
    c = one(r)
    assert c.status == "supported" and c.version == 2
    rc = [x for x in llm.calls if x[1] == "researcher"]
    added = json.dumps(rc[1][2][len(rc[0][2]) :])
    assert "not stated in Evidence: because speed" in added


def test_still_not_stated_after_last_revision_dropped_footer(tmp_path):
    r, llm = run(tmp_path, lambda m: reply(("adds async", True), ("because speed", False)))
    c = one(r)
    assert c.status == "dropped" and c.rejected_by == "critic"
    assert c.last_reason == "not stated in Evidence: because speed"
    assert "Revb: not stated in Evidence: because speed (critic)" in footer(r.report_md)
    assert llm.n("critic") == 3


def test_none_stated_is_unsupported_with_all_listed(tmp_path):
    r, _ = run(tmp_path, lambda m: reply(("a", False), ("b", False)))
    c = one(r)
    assert c.status == "dropped" and c.last_reason == "not stated in Evidence: a; b"
    assert [k.result for k in c.checks] == ["unsupported"] * 3


def test_partly_when_mixed(tmp_path):
    r, _ = run(tmp_path, lambda m: reply(("a", True), ("b", False)))
    assert [k.result for k in one(r).checks] == ["partly_supported"] * 3


def test_uncovered_version_is_partly_not_checked(tmp_path):
    first = claim(text="Async checkpoints in v1.8.2")
    r, _ = run(
        tmp_path,
        lambda m: reply(("adds async checkpoints", True)),
        first=first,
        suffix=" in v1.8.2",
    )
    c = one(r)
    assert c.status == "dropped"
    assert [k.result for k in c.checks] == ["partly_supported"] * 3
    assert c.last_reason == "not checked: 1.8.2"


def test_covered_version_passes(tmp_path):
    first = claim(text="Async checkpoints in v1.8.2")
    r, _ = run(tmp_path, lambda m: reply(("adds async checkpoints in v1.8.2", True)), first=first)
    assert one(r).status == "supported"


def test_both_parts_joined_by_space_pipe_space(tmp_path):
    first = claim(text="Async checkpoints in v1.8.2")
    r, _ = run(tmp_path, lambda m: reply(("adds it", False)), first=first, suffix=" in v1.8.2")
    assert one(r).last_reason == "not stated in Evidence: adds it | not checked: 1.8.2"


def test_detail_whitespace_collapsed_in_reason(tmp_path):
    r, _ = run(tmp_path, lambda m: reply(("bad\n  thing\t here", False)))
    assert one(r).last_reason == "not stated in Evidence: bad thing here"


def test_zero_details_unsupported(tmp_path):
    r, _ = run(tmp_path, lambda m: CriticReply(details=[]))
    c = one(r)
    assert c.status == "dropped"
    assert c.last_reason == "critic returned no Details"
    assert [k.result for k in c.checks] == ["unsupported"] * 3


# ---- error reasons


def test_model_error(tmp_path):
    r, _ = run(tmp_path, lambda m: RuntimeError("boom"))
    c = one(r)
    assert c.status == "dropped" and c.last_reason == "RuntimeError: boom"
    assert "Revb: RuntimeError: boom (critic)" in footer(r.report_md)


@pytest.mark.parametrize(
    "text",
    [
        "this is not json",
        '{"details":[{"detail":"adds async","stated":tr',
        '{"details":[{"detail":"   ","stated":true}]}',
    ],
    ids=["not-json", "cut-off", "empty-detail"],
)
def test_invalid_reply_does_not_validate(tmp_path, text):
    r, _ = run(tmp_path, lambda m: text)
    c = one(r)
    assert c.status == "dropped"
    assert c.last_reason == "critic reply did not validate"
    assert [k.result for k in c.checks] == ["unsupported"] * 3


# ---- summary check


def test_summary_with_unstated_detail_dropped_highlights_kept(tmp_path):
    class L(test_08.LLM):
        def chat(self, *, branch, role, messages, tools=None, schema=None):
            if branch == "merge" and role == "critic":
                r = res()
                r.parsed = reply(("first point", True), ("invented reason", False))
                return r
            return super().chat(
                branch=branch, role=role, messages=messages, tools=tools, schema=schema
            )

    s = test_08.section(test_08.go(tmp_path, L(summary="Okay one. Okay two.")).report_md)
    assert "Okay one" not in s
    for i in (1, 2, 3):
        assert f"claim-text-{i}" in s


def test_summary_all_stated_kept(tmp_path):
    class L(test_08.LLM):
        def chat(self, *, branch, role, messages, tools=None, schema=None):
            if branch == "merge" and role == "critic":
                r = res()
                r.parsed = reply(("first point", True))
                return r
            return super().chat(
                branch=branch, role=role, messages=messages, tools=tools, schema=schema
            )

    s = test_08.section(test_08.go(tmp_path, L(summary="Okay one. Okay two.")).report_md)
    assert "Okay one. Okay two." in s
