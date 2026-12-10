from datetime import UTC, date, datetime

import pytest
from fakes import release

from research_agent.watch import (
    Budget,
    Share,
    WatchFileError,
    default_end_date,
    in_window,
    load_watch,
    split_budget,
    window,
)

VALID = 'name = "agent-frameworks"\ntopic = "t"\nseeds = ["langchain-ai/langgraph"]\n'


def write(tmp_path, text):
    p = tmp_path / "w.toml"
    p.write_text(text)
    return p


def test_valid_watch_gets_defaults(tmp_path):
    w = load_watch(write(tmp_path, VALID))
    assert w.window_days == 7
    b = w.budget
    assert (b.searches, b.fetches, b.researcher_tokens) == (10, 30, 200_000)
    assert (b.revisions, b.discovery_searches, b.discovery_fetches) == (2, 3, 8)


@pytest.mark.parametrize(
    ("text", "field"),
    [
        (VALID + "extra = 1\n", "extra"),
        (VALID.replace("agent-frameworks", "Bad_Name"), "name"),
        (VALID.replace("langchain-ai/langgraph", "no-slash"), "seeds"),
        (VALID + "[budget]\nsearches = 2\n", "discovery_searches"),
        (VALID + "[budget]\nfetches = 5\n", "discovery_fetches"),
        (VALID + "[budget]\nbogus = 1\n", "budget.bogus"),
        ('name = "a"\nseeds = []\n', "topic"),
        ("not toml [", "w.toml"),
    ],
)
def test_invalid_watch_names_the_field(tmp_path, text, field):
    with pytest.raises(WatchFileError, match=field):
        load_watch(write(tmp_path, text))


def test_window_ends_at_midnight_after_end_date():
    start, end = window(date(2026, 1, 8), 7)
    assert end == datetime(2026, 1, 9, tzinfo=UTC)
    assert start == datetime(2026, 1, 2, tzinfo=UTC)


def test_default_end_date_is_yesterday_utc():
    assert default_end_date(datetime(2026, 1, 9, 0, 0, 1, tzinfo=UTC)) == date(2026, 1, 8)


def test_in_window_boundaries_and_flags():
    start, end = window(date(2026, 1, 8), 7)
    assert not in_window(release("at-start", "2026-01-02T00:00:00"), start, end)
    assert in_window(release("after-start", "2026-01-02T00:00:01"), start, end)
    assert in_window(release("at-end", "2026-01-09T00:00:00"), start, end)
    assert not in_window(release("after-end", "2026-01-09T00:00:01"), start, end)
    assert not in_window(release("d", "2026-01-05T00:00:00", draft=True), start, end)
    assert not in_window(release("p", "2026-01-05T00:00:00", prerelease=True), start, end)


def test_split_budget_reserves_discovery_then_splits_evenly_rounding_down():
    # 7 searches and 22 fetches over three Seeds: 2 and 7 each, one more of each for the first
    shares = split_budget(Budget(), ["a/a", "b/b", "c/c"])
    assert shares["discovery"] == Share(3, 8, 50_000)
    assert [(shares[s].searches, shares[s].fetches) for s in ("a/a", "b/b", "c/c")] == [
        (3, 8),
        (2, 7),
        (2, 7),
    ]


def test_split_budget_gives_leftovers_one_each_in_watch_file_order():
    shares = split_budget(Budget(searches=5, fetches=10), ["c/c", "a/a", "b/b"])
    # 2 searches and 2 fetches over three Seeds: none each, the first two in the list get one
    assert [shares[s].searches for s in ("c/c", "a/a", "b/b")] == [1, 1, 0]
    assert [shares[s].fetches for s in ("c/c", "a/a", "b/b")] == [1, 1, 0]


def test_split_budget_has_no_share_for_a_seed_left_out_and_tokens_include_discovery():
    shares = split_budget(Budget(researcher_tokens=300), ["a/a"])
    assert set(shares) == {"discovery", "a/a"}
    assert shares["a/a"].tokens == shares["discovery"].tokens == 150


def test_split_budget_with_no_seeds_still_returns_discovery():
    assert split_budget(Budget(researcher_tokens=90), ["a/a", "b/b"])["discovery"].tokens == 30
    assert list(split_budget(Budget(), [])) == ["discovery"]
