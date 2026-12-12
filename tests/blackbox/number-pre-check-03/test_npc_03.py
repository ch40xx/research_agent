"""Slice 03: the matched Release own tag/title numbers count as stated (Seed, notes only)."""

import sys
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

root = Path(__file__).parent.parent
sys.path.insert(0, str(root / "02b"))
sys.path.insert(0, str(root / "06"))
sys.path.insert(0, str(root / "09"))
sys.path.insert(0, str(root / "13"))
sys.path.insert(0, str(root / "number-pre-check-02"))
from test_02b import LLM, claim, rel, res, submit  # noqa: E402
from test_06 import call  # noqa: E402
from test_09 import LLM as DLLM  # noqa: E402
from test_09 import dclaim, fetch  # noqa: E402
from test_09 import go as dgo  # noqa: E402
from test_13 import SUP, UNS, entry, verdict  # noqa: E402
from test_npc_02 import row, run  # noqa: E402

from research_agent.guard import missing_numbers  # noqa: E402
from research_agent.ports import Page, Release  # noqa: E402
from research_agent.run import run_watch  # noqa: E402
from research_agent.watch import Watch  # noqa: E402

PREFIX = "numbers not in evidence: "
TAG = "langgraph==1.3.0"
EV = "adds async support for checkpoints"
BODY = "Fixes. " + EV + ". More."
TEXT = "Release 1.3.0 adds async support for checkpoints"


class Web:
    def __init__(self, releases, page="page says adds async support for checkpoints"):
        self.r, self.page = releases, page

    def releases(self, seed, since):
        return self.r.get(seed, [])

    def fetch(self, url):
        return Page(url=url, final_url=url, text=self.page)

    def search(self, q):
        raise AssertionError("no search")


def go(tmp_path, llm, releases):
    w = Watch(name="w1", topic="t", seeds=["o/a"])
    return run_watch(
        w,
        llm=llm,
        web=Web({"o/a": releases}),
        reports_dir=tmp_path / "r",
        end_date=date(2026, 12, 6),
    )


def seed_run(tmp_path, text, tag=TAG, rels=None, ev=EV):
    rels = rels or [rel("o/a", tag=TAG, body=BODY)]
    llm = LLM(lambda b, n: submit(claim(text, ev=ev, tag=tag)) if n == 1 else res("done"))
    r = go(tmp_path, llm, rels)
    return r, llm


def test_own_tag_version_passes_to_critic(tmp_path):
    r, llm = seed_run(tmp_path, TEXT)
    assert r.claims[0].status == "supported" and llm.n("critic") == 1


def test_own_title_version_passes(tmp_path):
    rels = [
        Release(
            tag="stable",
            name="Version 1.3.0",
            url="https://github.com/o/a/releases/tag/stable",
            published_at=datetime(2026, 12, 3, tzinfo=UTC),
            body=BODY,
            draft=False,
            prerelease=False,
        )
    ]
    r, llm = seed_run(tmp_path, TEXT, tag="stable", rels=rels)
    assert r.claims[0].status == "supported" and llm.n("critic") == 1


def test_other_release_version_still_fails(tmp_path):
    rels = [rel("o/a", tag=TAG, body=BODY), rel("o/a", tag="langgraph==1.2.0", body="x")]
    r, llm = seed_run(tmp_path, "Release 1.3.0 replaces 1.2.0 and adds async support", rels=rels)
    c = [c for c in r.claims if c.release_tag == TAG][0]
    assert c.rejected_by == "guard" and c.last_reason == PREFIX + "1.2.0"
    assert llm.n("critic") == 0


def test_invented_tag_rejected_as_not_in_window(tmp_path):
    r, llm = seed_run(tmp_path, TEXT, tag="langgraph==1.4.0")
    c = r.claims[0]
    assert c.status != "supported" and "tag not in window" in c.last_reason
    assert llm.n("critic") == 0


def test_other_missing_number_still_fails_alone(tmp_path):
    r, llm = seed_run(tmp_path, "Release 1.3.0 adds async support, needs >=5.17.0")
    c = r.claims[0]
    assert c.rejected_by == "guard" and c.last_reason == PREFIX + "5.17.0"
    assert llm.n("critic") == 0


def test_claim_from_non_release_page_gets_no_allowance(tmp_path):
    url = "https://ex.com/blog"
    c = claim(TEXT, url=url, ev="adds async support", tag=TAG)

    def script(b, n):
        return call("fetch", url=url) if n == 1 else submit(c) if n == 2 else res("done")

    llm = LLM(script)
    r = go(tmp_path, llm, [rel("o/a", tag=TAG, body=BODY)])
    got = r.claims[0]
    assert got.rejected_by == "guard" and got.last_reason == PREFIX + "1.3.0"
    assert llm.n("critic") == 0


def test_discovery_claim_gets_no_allowance(tmp_path):
    # the seed's release is tagged 1.3.0, but a Discovery Claim may not borrow its version
    llm = DLLM([fetch(), submit_d(dclaim("disc 1.3.0 news", ev="page text"))])
    rels = {"o/a": [rel("o/a", tag=TAG)]}
    r = dgo(tmp_path, llm, releases=rels)
    c = [c for c in r.claims if c.branch == "discovery"][0]
    assert c.rejected_by == "guard" and c.last_reason == PREFIX + "1.3.0"


def submit_d(c):
    from test_06 import submit as s

    return s(c)


def test_function_default_unchanged():
    assert missing_numbers(TEXT, EV) == ["1.3.0"]


def test_function_accepts_release_tag():
    # shortcut: third-arg shape (tag string) is a guess from the ticket; spec-gap if it fails
    assert missing_numbers(TEXT, EV, TAG) == []
    assert missing_numbers("Release 1.2.0 " + EV, EV, TAG) == ["1.2.0"]


# eval

CL = "release 1.3.0 adds async"
EVN = "adds async"


def erow(rid, label, tag=None, notes=None, claim_text=CL):
    r = row(rid, label, claim_text, EVN)
    if tag is not None:
        r["release_tag"] = tag
    if notes is not None:
        r["from_release_notes"] = notes
    return r


def test_eval_allowance_only_with_both_fields(tmp_path):
    rows = [
        erow("w/d/ok_a", UNS, TAG, True),
        erow("w/d/bad_b", UNS, TAG, False),
        erow("w/d/bad_c", UNS, TAG),
        erow("w/d/bad_d", SUP, None, True),
        erow("w/d/bad_e", UNS),
        erow("w/d/bad_f", UNS, TAG, True, claim_text=CL + " and 1.2.0"),
    ]
    res_ = run(tmp_path, rows, lambda m, r: None if "/bad_" in r["id"] else verdict(SUP))
    assert res_["pre_check"] == {"rejected": 5, "rejected_supported": 1}
    e = entry(res_, "alpha")
    # ok_a went to the critic (supported, labelled unsupported): one false accept of 5
    assert e["false_accept"]["k"] == 1 and e["false_accept"]["n"] == 5


def test_eval_allowed_row_scored_from_critic(tmp_path):
    rows = [erow("w/d/ok_a", SUP, TAG, True)]
    e = entry(run(tmp_path, rows, lambda m, r: verdict(UNS)), "alpha")
    assert e["false_reject"] == {"k": 1, "n": 1, "rate": 1.0}


@pytest.mark.parametrize("n", [0])
def test_eval_old_rows_without_fields_still_read(tmp_path, n):
    rows = [row("w/d/ok_s", SUP, "no numbers", "x")]
    assert run(tmp_path, rows, lambda m, r: verdict(SUP))["pre_check"]["rejected"] == 0
