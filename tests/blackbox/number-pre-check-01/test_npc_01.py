import json
import logging
import sys
from pathlib import Path

import pytest

root = Path(__file__).parent.parent
sys.path.insert(0, str(root / "02b"))
sys.path.insert(0, str(root / "03"))
sys.path.insert(0, str(root / "09"))
from test_02b import BODY, EV, LLM, claim, go, rel, submit  # noqa: E402
from test_03 import rev, script  # noqa: E402
from test_09 import LLM as DLLM  # noqa: E402
from test_09 import dclaim, fetch  # noqa: E402
from test_09 import go as dgo  # noqa: E402

from research_agent.guard import missing_numbers  # noqa: E402

PREFIX = "numbers not in evidence: "


@pytest.mark.parametrize(
    "claim_text,evidence,out",
    [
        ("fixed in 1.8", "released 1.8.3 today", ["1.8"]),
        ("fixed in 1.8.3", "released 1.8.3 today", []),
        ("3 new tools", "13 new tools", ["3"]),
        ("v1.8.2 shipped", "tag v1.8.2 shipped", []),
        ("1.8.2 shipped", "tag v1.8.2 shipped", []),
        ("alpha 3", "release 1.0.0-alpha.3", []),
        ("bumps 1.8.3", "langchain-core==1.8.3", []),
        ("bumps langchain-core==1.8.3", "langchain-core==1.8.3", []),
        ("fixed in 1.6.2.", "version 1.6.2 out", []),
        ("1,000 users", "1000 users", []),
        ("1000 users", "1,000 users", []),
        ("no numbers here", "anything 5", []),
        ("", "", []),
        ("uses 7 and 1.8.2 and 7 and 1.8.2", "none", ["7", "1.8.2"]),
        ("see 10 then 2 then 10", "has 5", ["10", "2"]),
        ("limit <10", "limit under ten", ["10"]),
    ],
)
def test_missing_numbers_table(claim_text, evidence, out):
    assert missing_numbers(claim_text, evidence) == out


def test_missing_numbers_normalised_text():
    assert missing_numbers("**Fixed** in `1.8.2`", "Fixed in 1.8.2") == []


def reasons(r, text):
    return [c for c in r.claims if c.text == text]


def test_claim_rejected_with_exact_reason_no_critic(tmp_path):
    t = "Async 1.8.2 and 10 and 1.8.2"
    llm = LLM(script(submit(claim(t))))
    r = go(tmp_path, llm, {"o/a": [rel("o/a")]})
    c = r.claims[0]
    reason = PREFIX + "1.8.2, 10"
    assert llm.n("critic") == 0
    assert c.rejected_by == "guard" and c.last_reason == reason and c.status != "supported"
    assert [(k.by, k.result, k.reason) for k in c.checks] == [("guard", "unsupported", reason)]
    assert t not in r.report_md.split("\n---\n")[0]


def test_revision_turn_shows_reason_and_revised_reaches_critic(tmp_path):
    llm = LLM(script(submit(claim("Async 1.8.2")), submit(rev(text="Async, no number"))))
    r = go(tmp_path, llm, {"o/a": [rel("o/a")]})
    rc = [c for c in llm.calls if c[1] == "researcher"]
    assert PREFIX + "1.8.2" in json.dumps(rc[1][2])
    c = r.claims[0]
    assert c.status == "supported" and c.version == 2
    assert [(k.by, k.result) for k in c.checks] == [
        ("guard", "unsupported"),
        ("critic", "supported"),
    ]
    assert llm.n("critic") == 1


def test_still_rejected_after_rounds_is_dropped(tmp_path):
    llm = LLM(script(submit(claim("a 5")), submit(rev(text="b 6")), submit(rev(text="c 7"))))
    r = go(tmp_path, llm, {"o/a": [rel("o/a")]})
    c = r.claims[0]
    assert (c.status, c.rejected_by, c.last_reason) == ("dropped", "guard", PREFIX + "7")
    assert llm.n("critic") == 0


def test_evidence_not_found_gets_only_that_reason(tmp_path):
    llm = LLM(script(submit(claim("Has 99 in it", ev="invented 99 text"))))
    r = go(tmp_path, llm, {"o/a": [rel("o/a")]})
    c = r.claims[0]
    assert c.last_reason == "evidence not found in source"
    assert [k.reason for k in c.checks][0] == "evidence not found in source"
    assert "numbers" not in json.dumps([k.reason for k in c.checks])


def test_claim_naming_a_tag_number_evidence_lacks_is_rejected(tmp_path):
    # ADR-0023 lets a Claim name its own Release's tag (v1 here); another number is still checked
    assert "2" not in EV and "2" not in BODY.split("in the")[0]
    llm = LLM(script(submit(claim("Async support landed in v2"))))
    r = go(tmp_path, llm, {"o/a": [rel("o/a")]})
    c = r.claims[0]
    assert c.rejected_by == "guard" and c.last_reason == PREFIX + "2"
    assert llm.n("critic") == 0


def test_claim_numbers_stated_pass_to_critic(tmp_path):
    ev = "Added async support for checkpoints in v1"
    llm = LLM(script(submit(claim("Async in v1", ev=ev))))
    r = go(tmp_path, llm, {"o/a": [rel("o/a", body=ev + ". Other.")]})
    assert r.claims[0].status == "supported" and llm.n("critic") == 1


def test_guard_log_counts_number_rejection(tmp_path, caplog):
    caplog.set_level(logging.INFO)
    go(tmp_path, LLM(script(submit(claim("A"), claim("B 4")))), {"o/a": [rel("o/a")]})
    recs = [r for r in caplog.records if r.name == "research_agent.guard.o/a"]
    assert any("guard_rejected=1 of 2" in r.getMessage() for r in recs)


def test_discovery_claim_is_checked(tmp_path):
    llm = DLLM([fetch(), submit_d("disc 42")])
    r = dgo(tmp_path, llm)
    cs = [c for c in r.claims if c.branch == "discovery"]
    assert cs and all(c.status != "supported" for c in cs)
    assert cs[0].rejected_by == "guard" and cs[0].last_reason == PREFIX + "42"
    assert "disc 42" not in r.report_md.split("\n---\n")[0]


def submit_d(text):
    from test_06 import submit

    return submit(dclaim(text))
