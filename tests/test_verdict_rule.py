import pytest
from pydantic import ValidationError

from research_agent.claims import CriticReply, MarkedDetail, verdict_from


def d(text: str, stated: bool = True) -> MarkedDetail:
    return MarkedDetail(detail=text, stated=stated)


def test_no_details_is_unsupported():
    v = verdict_from([], "x 1.2")
    assert (v.verdict, v.reason) == ("unsupported", "critic returned no Details")


def test_all_stated_and_covered_is_supported():
    v = verdict_from([d("adds a"), d("fixes b")], "adds a, fixes b")
    assert (v.verdict, v.reason) == (
        "supported",
        "every Detail stated in Evidence: adds a; fixes b",
    )


def test_none_stated_is_unsupported_even_with_uncovered_token():
    v = verdict_from([d("a", False), d("b", False)], "released 1.2")
    assert v.verdict == "unsupported"
    assert v.reason == "not stated in Evidence: a; b | not checked: 1.2"


def test_some_stated_is_partly_supported():
    v = verdict_from([d("a"), d("b", False)], "claim")
    assert (v.verdict, v.reason) == ("partly_supported", "not stated in Evidence: b")


def test_all_stated_but_uncovered_token_is_partly_supported():
    v = verdict_from([d("shipped the thing")], "shipped in v1.8.2")
    assert (v.verdict, v.reason) == ("partly_supported", "not checked: 1.8.2")


def test_order_decides_zero_details_before_everything():
    assert verdict_from([], "").reason == "critic returned no Details"


def test_order_none_stated_wins_over_partly():
    # case 3 comes before case 4: all unstated is unsupported, not partly
    assert verdict_from([d("a", False)], "").verdict == "unsupported"


@pytest.mark.parametrize(
    ("claim", "detail", "uncovered"),
    [
        ("v1.8.2", "1.8.2", ""),
        ("langchain-anthropic==1.7.11", "version 1.7.11", ""),
        ("needs 3.10+", "3.10", ""),
        ("50% faster", "50", ""),
        ("2x faster", "2", ""),
        ("1.2.x line", "1.2", ""),
        ("fixes #1234", "1234", ""),
        ("3.10-3.12", "3.10", "3.12"),
        ("gpt-6.2", "6.2", ""),
        ("shipped 1.2.", "1.2", ""),
        ("1,000 rows", "1000", ""),
        ("1000 rows", "1,000", ""),
        ("3,4", "34", ""),
        ("v1.2.3", "`1.2.3`", ""),
        ("`1.2.3`", "1.2.3", ""),
        ("pydantic>=2.0", "2.0", ""),
        ("uses 3", "0.3.1", "3"),
        ("1.2 and 1.2 and 7 and 7", "nothing", "1.2; 7"),
        ("7 then 1.2 then 7", "nothing", "7; 1.2"),
    ],
)
def test_coverage(claim, detail, uncovered):
    v = verdict_from([d(detail)], claim)
    assert (v.reason.removeprefix("not checked: ") if uncovered else "") == uncovered
    assert (v.verdict == "supported") == (not uncovered)


def test_coverage_pools_all_details():
    assert verdict_from([d("1.2"), d("3.4")], "1.2 and 3.4").verdict == "supported"


def test_reason_keeps_reply_order_and_collapses_whitespace():
    v = verdict_from([d("a\n  b", False), d("c"), d("d\tx", False)], "9")
    assert v.reason == "not stated in Evidence: a b; d x | not checked: 9"


def test_reply_forbids_extras_and_blank_detail():
    with pytest.raises(ValidationError):
        MarkedDetail(detail="a", stated=True, extra=1)
    with pytest.raises(ValidationError):
        CriticReply(details=[], extra=1)
    for blank in ("", "  \n\t"):
        with pytest.raises(ValidationError):
            MarkedDetail(detail=blank, stated=True)
