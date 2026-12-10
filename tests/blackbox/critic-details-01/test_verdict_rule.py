"""Slice 01: MarkedDetail, CriticReply, verdict_from (spec: Interfaces > Contracts)."""

import pytest
from pydantic import ValidationError

from research_agent.claims import CriticReply, MarkedDetail, verdict_from


def d(text: str, stated: bool = True) -> MarkedDetail:
    return MarkedDetail(detail=text, stated=stated)


def uncovered(claim: str, *details: str) -> str | None:
    """Return the 'not checked' part of the reason, or None if fully covered."""
    v = verdict_from([d(x) for x in details], claim)
    if v.verdict == "supported":
        return None
    assert v.verdict == "partly_supported"
    return v.reason.removeprefix("not checked: ")


# schema


def test_extra_fields_forbidden():
    with pytest.raises(ValidationError):
        MarkedDetail(detail="x", stated=True, why="y")
    with pytest.raises(ValidationError):
        CriticReply(details=[], verdict="supported")


@pytest.mark.parametrize("bad", ["", "   ", "\n\t "])
def test_blank_detail_rejected(bad):
    with pytest.raises(ValidationError):
        MarkedDetail(detail=bad, stated=True)


def test_reply_validates_json():
    r = CriticReply.model_validate_json('{"details":[{"detail":"a","stated":false}]}')
    assert r.details[0].stated is False


# cases


def test_case1_no_details():
    v = verdict_from([], "adds 1.2")
    assert (v.verdict, v.reason) == ("unsupported", "critic returned no Details")


def test_case2_supported_reason():
    v = verdict_from([d("adds A"), d("in v1.2")], "adds A in v1.2")
    assert v.verdict == "supported"
    assert v.reason == "every Detail stated in Evidence: adds A; in v1.2"


def test_case3_none_stated():
    v = verdict_from([d("a", False), d("b", False)], "a b")
    assert v.verdict == "unsupported"
    assert v.reason == "not stated in Evidence: a; b"


def test_case4_mixed():
    v = verdict_from([d("a"), d("b", False), d("c", False)], "a b c")
    assert v.verdict == "partly_supported"
    assert v.reason == "not stated in Evidence: b; c"


def test_case4_all_stated_token_uncovered():
    v = verdict_from([d("adds A")], "adds A in 1.2")
    assert v.verdict == "partly_supported"
    assert v.reason == "not checked: 1.2"


def test_order_none_stated_beats_uncovered_case3_with_both_parts():
    v = verdict_from([d("a", False)], "a 9")
    assert v.verdict == "unsupported"
    assert v.reason == "not stated in Evidence: a | not checked: 9"


def test_both_parts_joiner_in_partly():
    v = verdict_from([d("a"), d("b", False)], "a b 7 8")
    assert v.verdict == "partly_supported"
    assert v.reason == "not stated in Evidence: b | not checked: 7; 8"


def test_empty_beats_everything():
    assert verdict_from([], "").verdict == "unsupported"


def test_claim_without_tokens_all_stated_supported():
    assert verdict_from([d("x")], "no numbers here").verdict == "supported"


# reason formatting


def test_whitespace_collapsed_and_order_kept():
    v = verdict_from([d("  b \n\t c "), d("a  a")], "")
    assert v.reason == "every Detail stated in Evidence: b c; a a"


def test_unstated_listed_in_reply_order():
    v = verdict_from([d("z", False), d("a", True), d("m", False)], "")
    assert v.reason == "not stated in Evidence: z; m"


# coverage check


@pytest.mark.parametrize(
    ("claim", "detail"),
    [
        ("v1.8.2", "1.8.2"),
        ("langchain-anthropic==1.7.11", "1.7.11"),
        ("3.10+", "3.10"),
        ("50%", "50"),
        ("2x", "2"),
        ("1.2.x", "1.2"),
        ("#1234", "1234"),
        ("gpt-6.2", "6.2"),
        ("fixed in 1.2.", "1.2"),
        ("1,000", "1000"),
        ("3,4", "34"),
        ("`v1.8.2`", "v1.8.2"),
        ("pydantic>=2.0", "pydantic 2.0"),
    ],
)
def test_token_covered(claim, detail):
    assert uncovered(claim, detail) is None


def test_range_gives_two_tokens():
    assert uncovered("3.10-3.12", "3.10") == "3.12"
    assert uncovered("3.10-3.12", "3.10 and 3.12") is None


def test_comma_in_detail_also_dropped():
    assert uncovered("1000", "1,000") is None


def test_comma_not_between_digits_kept_as_separator():
    assert uncovered("1, 2", "1") == "2"


def test_whole_token_not_substring():
    assert uncovered("3", "0.3.1") == "3"
    assert uncovered("1.2", "1.2.3") == "1.2"
    assert uncovered("1.2.3", "1.2") == "1.2.3"


def test_pydantic_not_covered():
    assert uncovered("pydantic>=2.0", "pydantic 2") == "2.0"


def test_comma_digits_not_covered():
    assert uncovered("3,4", "3 and 4") == "34"


def test_uncovered_claim_order_no_repeats():
    assert uncovered("9 then 5 then 9 then 1", "nothing") == "9; 5; 1"


def test_token_covered_by_any_detail_even_unstated():
    v = verdict_from([d("a", False), d("1.2", True)], "a 1.2")
    assert v.reason == "not stated in Evidence: a"


def test_pure():
    ds = [d("a"), d("b", False)]
    assert verdict_from(ds, "x 1") == verdict_from(ds, "x 1")
    assert [x.detail for x in ds] == ["a", "b"]
