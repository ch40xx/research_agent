import pytest
from fakes import release

from research_agent.guard import (
    EVIDENCE_NOT_FOUND,
    SOURCE_NOT_SHOWN,
    TAG_NOT_IN_WINDOW,
    evidence_found,
    guard_reason,
    match_release,
    missing_numbers,
    normalise,
    own_release_text,
)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("ＡＢＣ ﬁx", "abc fix"),  # NFKC folds full-width and ligatures, then lowercase
        ("It’s ‘x’ ‚y‛ 5′", "it's 'x' 'y' 5'"),
        ("“a” „b“ 5″", '"a" "b" 5\'\''),  # NFKC splits ″ into two primes first
        ("a–b—c‒d−e", "a-b-c-d-e"),
        ("see [the docs](https://x.io/a_b) now", "see the docs now"),
        ("**bold** _it_ `code`", "bold it code"),
        ("# Title\n## Sub\n> quoted", "title sub quoted"),
        ("a # b > c", "a # b > c"),  # only at the start of a line
        ("  a \n\t b\n\n c ", "a b c"),
    ],
)
def test_normalise_each_mapping(raw, expected):
    assert normalise(raw) == expected


def test_link_is_unwrapped_before_underscores_are_removed():
    assert normalise("[a_b](http://x/c_d)") == "ab"


def test_evidence_found_ignores_markdown_quotes_and_whitespace():
    notes = "## Fixed\n- Added `retry_on` — it’s **faster**\n  than before"
    assert evidence_found('Added retry_on - it\'s faster than "before"'.replace('"', ""), notes)
    assert not evidence_found("Added retry_on and slower", notes)


def test_empty_evidence_is_never_found():
    assert not evidence_found("", "anything")
    assert not evidence_found(" *`_ ", "anything")


RELS = [
    release("v1", "2026-01-06T00:00:00", body="Added streaming."),
    release("v2", "2026-01-07T00:00:00", body="Removed the old API."),
]


def test_guard_passes_evidence_from_the_named_release():
    assert guard_reason(RELS[0].url + "/", "added STREAMING", "v1", RELS) is None


def test_guard_matches_against_the_named_releases_notes_not_another():
    assert guard_reason(RELS[0].url, "Removed the old API", "v1", RELS) == EVIDENCE_NOT_FOUND


def test_guard_rejects_unshown_source_and_foreign_tag():
    assert guard_reason("https://evil.example/x", "added streaming", "v1", RELS) == SOURCE_NOT_SHOWN
    assert guard_reason(RELS[0].url, "added streaming", "v9", RELS) == TAG_NOT_IN_WINDOW
    assert guard_reason(RELS[0].url, "added streaming", None, RELS) == TAG_NOT_IN_WINDOW


def test_source_url_fragment_and_trailing_slash_are_ignored():
    assert guard_reason(RELS[0].url + "#x", "added streaming", "v1", RELS) is None


def test_linked_page_claim_is_checked_against_the_fetched_text():
    pages = {"https://docs.example/why": "Streaming lowers latency for long answers."}
    assert guard_reason("https://docs.example/why", "lowers latency", "v1", RELS, pages) is None
    # a page fetched under a redirect is stored under both urls and found by either
    assert guard_reason("https://docs.example/why/#x", "lowers latency", "v1", RELS, pages) is None
    assert guard_reason("https://docs.example/why", "cuts cost", "v1", RELS, pages) == (
        EVIDENCE_NOT_FOUND
    )


def test_linked_page_claim_needs_a_page_shown_in_this_branch():
    pages = {"https://docs.example/why": "text"}
    assert guard_reason("https://docs.example/other", "text", "v1", RELS, pages) == SOURCE_NOT_SHOWN
    assert guard_reason("https://docs.example/other", "text", "v1", RELS) == SOURCE_NOT_SHOWN


def test_linked_page_claim_with_a_tag_outside_the_window_is_rejected():
    pages = {"https://docs.example/why": "text"}
    assert guard_reason("https://docs.example/why", "text", "v9", RELS, pages) == TAG_NOT_IN_WINDOW


TITLED = [
    release("1.2.25", "2026-01-06T00:00:00", body="Added streaming.", name="langgraph==1.2.25"),
    release("1.2.26", "2026-01-07T00:00:00", body="Fixed a crash.", name="langgraph==1.2.26"),
]


def test_guard_accepts_a_release_title_as_its_tag():
    url = TITLED[0].url
    assert guard_reason(url, "added streaming", "langgraph==1.2.25", TITLED) is None
    # evidence is checked against that Release's body, not another's
    assert guard_reason(url, "fixed a crash", "langgraph==1.2.25", TITLED) == EVIDENCE_NOT_FOUND


def test_exact_tag_beats_a_title_match():
    rels = [
        release("v2", "2026-01-06T00:00:00", body="from v2", name="v1"),
        release("v1", "2026-01-07T00:00:00", body="from v1"),
    ]
    assert match_release("v1", rels) is rels[1]


def test_title_shared_by_two_releases_matches_neither():
    rels = [release(t, "2026-01-06T00:00:00", name="same") for t in ("a", "b")]
    assert match_release("same", rels) is None
    assert guard_reason(rels[0].url, "x", "same", rels) == TAG_NOT_IN_WINDOW


def test_empty_title_never_matches():
    rels = [release("v1", "2026-01-06T00:00:00")]
    assert match_release("", rels) is None
    assert guard_reason(rels[0].url, "x", "", rels) == TAG_NOT_IN_WINDOW


@pytest.mark.parametrize(
    "claim,evidence,missing",
    [
        ("Fixed in 1.8.", "released 1.8.3", ["1.8"]),  # a prefix is not the whole number
        ("Adds 3 agents.", "adds 13 agents", ["3"]),
        ("Shipped 1.8.2.", "tag v1.8.2", []),  # letters before the number don't hide it
        ("Needs 3.", "1.0.0-alpha.3", []),
        ("Pinned to 1.8.3.", "langchain-core==1.8.3", []),
        ("Fixed in 1.6.2.", "fixed in 1.6.2", []),  # sentence-final period is not part of it
        ("Allows 1,000 items.", "allows 1000 items", []),
        ("Allows 1000 items.", "allows 1,000 items", []),
        ("Up to 1,000,000.", "up to 1000", ["1000000"]),
        ("Adds 2 and 1.8 and 2 and 1.8.", "adds 5", ["2", "1.8"]),  # once each, Claim order
        ("Streaming is supported.", "streaming is supported", []),
        ("Streaming is supported.", "added in 1.2", []),
        ("Uses 10 and 7.", "uses 7", ["10"]),
    ],
)
def test_missing_numbers(claim, evidence, missing):
    assert missing_numbers(claim, evidence) == missing


def test_release_numbers_count_as_stated_and_nothing_else_does():
    assert missing_numbers("1.3.0 drops 3.10 and 7.", "drops 3.10", "langgraph==1.3.0 v1") == ["7"]
    assert missing_numbers("Shipped 1.3.0.", "nothing") == ["1.3.0"]
    assert missing_numbers("Shipped 1.3.", "nothing", "langgraph==1.3.0") == ["1.3"]


def test_own_release_text_only_for_a_seed_claim_from_its_release_page():
    rel = release("v1.3.0", "2026-01-06T00:00:00", name="T")
    rels = [rel, release("v1.2.0", "2026-01-05T00:00:00")]
    assert own_release_text(rel.url, "v1.3.0", rels) == "v1.3.0 T"
    assert own_release_text(rel.url, "T", rels) == "v1.3.0 T"  # named by title
    assert own_release_text(rel.url, "v9", rels) == ""  # invented tag
    assert own_release_text("https://docs.example/p", "v1.3.0", rels) == ""
