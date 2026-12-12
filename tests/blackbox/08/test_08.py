import json
import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "06"))
from test_06 import Web, claim, rel, res, submit  # noqa: E402

from research_agent.claims import Verdict  # noqa: E402
from research_agent.run import run_watch  # noqa: E402
from research_agent.watch import Watch  # noqa: E402

B = {"discovery_searches": 0, "discovery_fetches": 0}


# the release states the numbers in the Claim texts (number pre-check)
NUMS = " ".join(str(i) for i in range(1, 10))


def cl(n):
    return {**claim("v1"), "text": f"claim-text-{n}", "evidence": NUMS}


class LLM:
    """researcher drafts n claims; merge-branch calls are scripted."""

    def __init__(
        self,
        n=4,
        ids=("o/a-2", "o/a-3", "o/a-1"),
        summary="One. Two.",
        summary_verdict="supported",
        sel_error=False,
        sum_error=False,
        claim_verdict=lambda k: "supported",
    ):
        self.n, self.ids, self.summary = n, ids, summary
        self.sv, self.sel_error, self.sum_error = summary_verdict, sel_error, sum_error
        self.cv, self.k = claim_verdict, 0
        self.merge, self.critic_msgs = [], []

    def chat(self, *, branch, role, messages, tools=None, schema=None):
        if branch == "merge":
            self.merge.append((role, schema))
            if role == "critic":
                self.critic_msgs.append(json.dumps(messages, default=str))
                r = res()
                r.parsed = Verdict(verdict=self.sv, reason="why")
                return r
            if schema is not None:
                if self.sel_error:
                    raise RuntimeError("selection boom")
                r = res()
                r.parsed = schema(ids=list(self.ids))
                return r
            if self.sum_error:
                raise RuntimeError("summary boom")
            return res(text=self.summary)
        if role == "critic":
            self.k += 1
            r = res()
            r.parsed = Verdict(verdict=self.cv(self.k), reason="why")
            return r
        return submit(*[cl(i) for i in range(1, self.n + 1)])


def go(tmp_path, llm):
    w = Watch(name="w1", topic="t", seeds=["o/a"], budget=B)
    return run_watch(
        w,
        llm=llm,
        web=Web({"o/a": [replace(rel("o/a", "v1"), body=NUMS)]}),
        reports_dir=tmp_path / "r",
        end_date=date(2026, 12, 6),
    )


def section(md):
    assert "## Highlights" in md
    return md.split("## Highlights")[1].split("\n## ")[0]


def test_three_picked_render_in_order(tmp_path):
    md = go(tmp_path, LLM()).report_md
    s = section(md)
    assert md.find("## Highlights") < md.find("## o/a")
    pos = [s.find(f"claim-text-{i}") for i in (2, 3, 1)]
    assert -1 not in pos and pos == sorted(pos)
    assert "claim-text-4" not in s
    assert s.count("- claim-text-") == 3
    assert "([source](https://github.com/o/a/releases/tag/v1))" in s


def test_selection_called_once_with_researcher(tmp_path):
    llm = LLM()
    go(tmp_path, llm)
    sel = [m for m in llm.merge if m[0] == "researcher" and m[1] is not None]
    assert len(sel) == 1


def test_summary_rendered_and_checked_with_claims_as_evidence(tmp_path):
    llm = LLM(summary="First point. Second point!")
    s = section(go(tmp_path, llm).report_md)
    assert "First point. Second point!" in s
    assert len(llm.critic_msgs) == 1
    for i in (1, 2, 3):
        assert f"claim-text-{i}" in llm.critic_msgs[0]
    assert "claim-text-4" not in llm.critic_msgs[0]


def test_three_sentences_left_out_highlights_stay(tmp_path):
    s = section(go(tmp_path, LLM(summary="A. B. C.")).report_md)
    assert "A. B. C." not in s and "claim-text-2" in s


def test_question_and_exclaim_count_as_sentences(tmp_path):
    s = section(go(tmp_path, LLM(summary="A? B! C")).report_md)
    assert "A? B! C" not in s


def test_decimal_not_a_sentence_end(tmp_path):
    s = section(go(tmp_path, LLM(summary="Version 1.5 shipped. Great")).report_md)
    assert "Version 1.5 shipped. Great" in s


def test_summary_failing_critic_left_out(tmp_path):
    for v in ("unsupported", "partly_supported"):
        s = section(go(tmp_path, LLM(summary="Okay one. Okay two.", summary_verdict=v)).report_md)
        assert "Okay one" not in s and "claim-text-2" in s


def test_summary_error_left_out(tmp_path):
    s = section(go(tmp_path, LLM(sum_error=True)).report_md)
    assert "claim-text-2" in s


def test_selection_error_no_highlights(tmp_path):
    md = go(tmp_path, LLM(sel_error=True)).report_md
    assert "## Highlights" not in md
    assert "claim-text-1" in md


def test_invalid_ids_no_highlights(tmp_path):
    bad = [
        ("o/a-1", "o/a-1", "o/a-2"),
        ("o/a-1", "o/a-2"),
        ("o/a-1", "o/a-2", "o/a-3", "o/a-4"),
        ("o/a-1", "o/a-2", "o/a-99"),
    ]
    for ids in bad:
        md = go(tmp_path, LLM(ids=ids)).report_md
        assert "## Highlights" not in md, ids


def test_unsupported_claim_id_rejected(tmp_path):
    # claim 4 never becomes supported; picking it is invalid
    llm = LLM(
        claim_verdict=lambda k: "unsupported" if k >= 4 else "supported",
        ids=("o/a-1", "o/a-2", "o/a-4"),
    )
    md = go(tmp_path, llm).report_md
    assert "## Highlights" not in md


def test_fewer_than_three_supported_no_call(tmp_path):
    llm = LLM(n=2)
    md = go(tmp_path, llm).report_md
    assert "## Highlights" not in md
    assert llm.merge == []


def test_three_claims_but_one_unsupported_no_call(tmp_path):
    llm = LLM(n=3, claim_verdict=lambda k: "unsupported" if k >= 3 else "supported")
    md = go(tmp_path, llm).report_md
    assert "## Highlights" not in md
    assert llm.merge == []


def test_exactly_three_supported_has_highlights(tmp_path):
    md = go(tmp_path, LLM(n=3, ids=("o/a-3", "o/a-2", "o/a-1"))).report_md
    assert "## Highlights" in md
