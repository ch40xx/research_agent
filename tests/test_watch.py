from datetime import UTC, date, datetime

import pytest
from fakes import release

from research_agent.watch import (
    WatchFileError,
    default_end_date,
    in_window,
    load_watch,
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
