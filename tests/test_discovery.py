import logging
from datetime import date

import pytest
from fakes import DISCOVERY_DOWN, FakeLLM, FakeWeb, reply
from test_graph import ONE, claim, ruling, submit

from research_agent.guard import SOURCE_NOT_SHOWN, TAG_NOT_IN_WINDOW, guard_reason, in_seed_repo
from research_agent.ports import Page, ToolCall
from research_agent.run import run_watch
from research_agent.watch import Budget, Watch

END = date(2026, 1, 8)
NEW = "https://news.example/new-thing"
PAGES = {
    NEW: Page(NEW, NEW, "NewThing launched today. It runs agents offline."),
    "https://github.com/crewaiinc/crewai/pull/1": Page(
        "https://github.com/crewaiinc/crewai/pull/1",
        "https://github.com/crewaiinc/crewai/pull/1",
        "Seed repo page.",
    ),
    "https://github.com/langchain-ai/langchain-community": Page(
        "https://github.com/langchain-ai/langchain-community",
        "https://github.com/langchain-ai/langchain-community",
        "A different repo.",
    ),
}


def found(url, evidence, text="Found it.", **kw):
    return {"text": text, "source_url": url, "evidence": evidence, "release_tag": None} | kw


def fetch(url):
    return reply(tool_calls=[ToolCall("f", "fetch", {"url": url})])


def discover(tmp_path, script, seeds=("a/one",), releases=None, budget=None, **kw):
    llm = FakeLLM(script)
    watch = Watch(name="demo", topic="agent tools", seeds=list(seeds), budget=budget or Budget())
    web = FakeWeb(releases or {}, pages=PAGES)
    res = run_watch(watch, llm=llm, web=web, reports_dir=tmp_path, end_date=END, **kw)
    return res, llm


def test_discovery_claims_fill_found_this_week_after_the_seed_sections(tmp_path):
    script = {
        ("discovery", "researcher", 1): fetch(NEW),
        ("discovery", "researcher", 2): submit(found(NEW, "It runs agents offline.", "It is new.")),
        ("discovery", "critic", 1): ruling(),
    }
    res, _ = discover(tmp_path, script)
    assert (
        f"## a/one\nNo Releases this week.\n\n## Found this week\n- It is new. ([source]({NEW}))\n"
        in (res.report_md)
    )
    (c,) = res.claims
    assert (c.branch, c.id, c.status, c.release_tag) == (
        "discovery",
        "discovery-1",
        "supported",
        None,
    )


def test_an_empty_found_section_says_nothing_found(tmp_path):
    res, _ = discover(tmp_path, {})
    assert "## Found this week\nNothing found.\n" in res.report_md


@pytest.mark.parametrize(
    "seed,url,filtered",
    [
        ("crewAIInc/crewAI", "https://github.com/crewaiinc/crewai/pull/1", True),
        ("langchain-ai/langchain", "https://github.com/langchain-ai/langchain-community", False),
    ],
)
def test_a_claim_from_a_seed_repo_is_filtered_but_a_lookalike_is_not(
    tmp_path, caplog, seed, url, filtered
):
    caplog.set_level(logging.INFO, logger="research_agent.guard")
    script = {
        ("discovery", "researcher", 1): fetch(url),
        ("discovery", "researcher", 2): submit(found(url, PAGES[url].text, "From a repo.")),
        ("discovery", "critic", 1): ruling(),
    }
    res, llm = discover(tmp_path, script, seeds=(seed,))
    (c,) = res.claims
    assert (c.status == "filtered") is filtered
    assert ("From a repo." in res.report_md) is (not filtered)
    # a filtered Claim is neither a Critic call nor a Dropped line, but it is in the log
    assert [k["key"] for k in llm.calls if k["key"][1] == "critic"] == (
        [] if filtered else [("discovery", "critic", 1)]
    )
    assert "### Dropped" not in res.report_md
    assert ("filtered=1" in caplog.messages) is filtered


def test_the_researcher_is_given_the_topic_and_the_seeds_to_skip(tmp_path):
    _, llm = discover(
        tmp_path, {("discovery", "researcher", 1): submit()}, seeds=("a/one", "b/two")
    )
    (call,) = [c for c in llm.calls if c["key"][0] == "discovery"]
    user = call["messages"][-1]["content"]
    assert "agent tools" in user and "- a/one" in user and "- b/two" in user


def test_a_failed_discovery_branch_gets_its_failed_line_and_the_report_still_writes(tmp_path):
    script = DISCOVERY_DOWN | {("a/one", "researcher", 1): submit()}
    res, _ = discover(tmp_path, script, releases={"a/one": [ONE]})
    assert "### Failed\n- discovery: ConnectionError\n" in res.report_md
    assert [(f.branch, f.kind) for f in res.failures][-1] == ("discovery", "ConnectionError")


def test_failures_and_budget_hits_sort_with_discovery_last(tmp_path):
    script = {
        ("a/one", "researcher", 1): ConnectionError("x"),
        ("discovery", "researcher", 1): fetch(NEW),
        ("discovery", "researcher", 2): fetch(NEW),
        ("discovery", "researcher", 3): submit(),
    }
    res, _ = discover(
        tmp_path,
        script,
        releases={"a/one": [ONE]},
        budget=Budget(discovery_fetches=1, discovery_searches=0, fetches=1),
    )
    assert [h.branch for h in res.budget_hits] == ["discovery"]
    assert "- discovery: fetches" in res.report_md
    assert [f.branch for f in res.failures] == ["a/one"]


def test_discovery_claims_do_not_count_toward_coverage_and_can_be_highlights(tmp_path):
    script = {
        ("a/one", "researcher", 1): submit(
            claim("One.", "Added streaming support."), claim("Two.", "Fixed a crash.")
        ),
        ("a/one", "critic", 1): ruling(),
        ("a/one", "critic", 2): ruling(),
        ("discovery", "researcher", 1): fetch(NEW),
        ("discovery", "researcher", 2): submit(found(NEW, "NewThing launched today.", "Three.")),
        ("discovery", "critic", 1): ruling(),
    }
    res, _ = discover(tmp_path, script, releases={"a/one": [ONE]})
    assert res.uncovered == []
    assert {c.branch for c in res.claims if c.status == "supported"} == {"a/one", "discovery"}


@pytest.mark.parametrize(
    "url,seeds,expected",
    [
        ("https://github.com/CrewAIInc/crewai", ["crewAIInc/crewAI"], True),
        ("https://github.com/crewaiinc/crewai/", ["crewAIInc/crewAI"], True),
        ("https://github.com/crewaiinc/crewai/issues/3", ["crewAIInc/crewAI"], True),
        ("https://github.com/langchain-ai/langchain-community", ["langchain-ai/langchain"], False),
        ("https://github.com/langchain-ai/langchain", ["langchain-ai/langchain"], True),
        ("https://gist.github.com/langchain-ai/langchain", ["langchain-ai/langchain"], False),
        ("http://github.com/langchain-ai/langchain", ["langchain-ai/langchain"], False),
        ("https://github.com/x/y", [], False),
    ],
)
def test_in_seed_repo(url, seeds, expected):
    assert in_seed_repo(url, seeds) is expected


def test_the_discovery_guard_skips_the_tag_check_but_still_needs_a_shown_page():
    pages = {"https://x.io/a": "Some page text."}
    assert guard_reason("https://x.io/a", "page text", None, [], pages, discovery=True) is None
    assert guard_reason("https://x.io/b", "page text", None, [], pages, True) == SOURCE_NOT_SHOWN
    # a Seed Claim with no tag still fails
    assert guard_reason("https://x.io/a", "page text", None, [], pages) == TAG_NOT_IN_WINDOW


def test_a_discovery_claim_with_a_number_its_evidence_lacks_is_rejected(tmp_path):
    script = {
        ("discovery", "researcher", 1): fetch(NEW),
        ("discovery", "researcher", 2): submit(
            found(NEW, "It runs agents offline.", "It runs 5 agents offline.")
        ),
        ("discovery", "researcher", 3): submit(),
    }
    res, llm = discover(tmp_path, script)
    (c,) = res.claims
    assert (c.status, c.rejected_by, c.last_reason) == (
        "withdrawn",
        "guard",
        "numbers not in evidence: 5",
    )
    assert [k for k in llm.calls if k["key"][:2] == ("discovery", "critic")] == []
