import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "06"))
from test_06 import Web, call, claim, fetch, rel, res, search, submit  # noqa: E402

from research_agent.claims import Verdict  # noqa: E402
from research_agent.run import run_watch  # noqa: E402
from research_agent.watch import Watch  # noqa: E402

PAGE = "page text"


def dclaim(text, url="https://ex.com/a", ev=PAGE):
    return {"id": None, "text": text, "source_url": url, "evidence": ev, "release_tag": None}


def fetch_of(url):
    return call("fetch", url=url)


class LLM:
    """seed branches submit one claim; discovery follows its own script (last repeats)."""

    def __init__(self, disc=None, disc_error=None, seed_claims=True, ids=None):
        self.disc, self.disc_error, self.seed_claims = disc, disc_error, seed_claims
        self.ids, self.n, self.disc_msgs = ids, {}, []

    def chat(self, *, branch, role, messages, tools=None, schema=None):
        if role == "critic":
            r = res()
            r.parsed = Verdict(verdict="supported", reason="why")
            return r
        if branch == "merge":
            if schema is not None:
                r = res()
                r.parsed = schema(ids=list(self.ids))
                return r
            return res(text="One. Two.")
        n = self.n[branch] = self.n.get(branch, 0) + 1
        if branch == "discovery":
            self.disc_msgs.append(json.dumps(messages, default=str))
            if self.disc_error:
                raise self.disc_error
            script = self.disc or [submit()]
            return script[min(n, len(script)) - 1]
        if n == 1 and self.seed_claims:
            return submit({**claim("v1", branch), "text": f"seedclaim-{branch}"})
        return res("d")


def go(tmp_path, llm, seeds=("o/a",), releases=None, **budget):
    w = Watch(name="w1", topic="t", seeds=list(seeds), budget=budget)
    rels = releases if releases is not None else {s: [rel(s)] for s in seeds}
    web = Web(rels)
    r = run_watch(w, llm=llm, web=web, reports_dir=tmp_path / "r", end_date=date(2026, 12, 6))
    r.web = web
    return r


def found(md):
    assert "## Found this week" in md
    return md.split("## Found this week")[1].split("\n---")[0]


def test_discovery_fills_found_this_week_after_seeds(tmp_path):
    llm = LLM([fetch(), submit(dclaim("disc-one"))])
    r = go(tmp_path, llm)
    md = r.report_md
    assert md.find("## o/a\n") < md.find("## Found this week")
    assert "- disc-one ([source](https://ex.com/a))" in found(md)
    assert "seedclaim-o/a" not in found(md)
    c = [c for c in r.claims if c.text == "disc-one"][0]
    assert c.status == "supported" and c.release_tag is None and c.branch == "discovery"


def test_found_section_after_every_seed(tmp_path):
    md = go(tmp_path, LLM([fetch(), submit(dclaim("disc-one"))]), seeds=("o/a", "o/b")).report_md
    assert md.find("## o/b\n") < md.find("## Found this week")


def test_empty_section_says_nothing_found(tmp_path):
    md = go(tmp_path, LLM([submit()])).report_md
    assert "Nothing found." in found(md)


def test_failed_discovery_failed_line(tmp_path):
    r = go(tmp_path, LLM(disc_error=ConnectionError("down")))
    assert "### Failed\n- discovery: ConnectionError" in r.report_md
    assert [(f.branch, f.kind) for f in r.failures] == [("discovery", "ConnectionError")]
    assert "seedclaim-o/a" in r.report_md


def test_seed_url_filtered_case_insensitive(tmp_path):
    url = "https://github.com/crewaiinc/crewai/pull/12"
    llm = LLM([fetch_of(url), submit(dclaim("sneaky", url))])
    r = go(tmp_path, llm, seeds=("crewAIInc/crewAI",))
    c = [c for c in r.claims if c.text == "sneaky"][0]
    assert c.status == "filtered"
    assert "sneaky" not in r.report_md  # not in section, not under Dropped


def test_seed_url_filtered_exact_repo_url_and_trailing_slash(tmp_path):
    urls = [
        "https://github.com/langchain-ai/langchain",
        "https://GitHub.com/LANGCHAIN-AI/langchain/",
    ]
    for i, url in enumerate(urls):
        llm = LLM([fetch_of(url), submit(dclaim(f"x{i}", url))])
        r = go(tmp_path, llm, seeds=("langchain-ai/langchain",))
        assert [c.status for c in r.claims if c.text == f"x{i}"] == ["filtered"]
        assert f"x{i}" not in r.report_md


def test_lookalike_repo_not_filtered(tmp_path):
    url = "https://github.com/langchain-ai/langchain-community"
    llm = LLM([fetch_of(url), submit(dclaim("kept-one", url))])
    r = go(tmp_path, llm, seeds=("langchain-ai/langchain",))
    assert [c.status for c in r.claims if c.text == "kept-one"] == ["supported"]
    assert "kept-one" in found(r.report_md)


def test_sibling_repo_same_owner_not_filtered(tmp_path):
    url = "https://github.com/langchain-ai/langgraph/releases"
    llm = LLM([fetch_of(url), submit(dclaim("other-repo", url))])
    r = go(tmp_path, llm, seeds=("langchain-ai/langchain",))
    assert "other-repo" in found(r.report_md)


def test_filtered_not_dropped_but_bad_evidence_is(tmp_path):
    url = "https://github.com/o/a/issues/1"
    llm = LLM(
        [fetch_of(url), submit(dclaim("filt", url), dclaim("bad-ev", "https://ex.com/a", "nope"))]
    )
    r = go(tmp_path, llm)
    assert "filt" not in r.report_md
    assert "bad-ev" in r.report_md.split("\n---\n")[-1]


def test_discovery_claims_do_not_cover_releases(tmp_path):
    llm = LLM([fetch(), submit(dclaim("disc-one"))], seed_claims=False)
    r = go(tmp_path, llm)
    assert r.uncovered == [("o/a", "v1")]
    assert "disc-one" in found(r.report_md)


def test_discovery_prompt_names_seeds(tmp_path):
    llm = LLM([submit()])
    go(tmp_path, llm, seeds=("o/a", "o/b"))
    assert "o/a" in llm.disc_msgs[0] and "o/b" in llm.disc_msgs[0]


def test_discovery_stays_in_its_share(tmp_path):
    llm = LLM([search(), search(), search(), submit(dclaim("late"))])
    r = go(tmp_path, llm, discovery_searches=1, searches=5)
    assert len(r.web.searches) == 1
    assert [(h.branch, h.limit) for h in r.budget_hits] == [("discovery", "searches")]


def test_discovery_claim_can_be_highlight(tmp_path):
    llm = LLM(
        [fetch(), submit(dclaim("disc-one"), dclaim("disc-two"))],
        ids=("discovery-1", "discovery-2", "o/a-1"),
    )
    md = go(tmp_path, llm).report_md
    hl = md.split("## Highlights")[1].split("\n## ")[0]
    assert "disc-one" in hl and "disc-two" in hl and "seedclaim-o/a" in hl


def test_discovery_revised_then_supported(tmp_path):
    bad = dclaim("fixme", ev="invented")
    good = {**dclaim("fixed"), "id": "discovery-1"}
    llm = LLM([fetch(), submit(bad), submit(good)])
    r = go(tmp_path, llm)
    assert "fixed" in found(r.report_md)
    assert [c.status for c in r.claims if c.branch == "discovery"] == ["supported"]


def test_no_seed_with_releases_discovery_still_runs(tmp_path):
    llm = LLM([fetch(), submit(dclaim("disc-one"))])
    r = go(tmp_path, llm, releases={"o/a": []})
    assert "No Releases this week." in r.report_md
    assert "disc-one" in found(r.report_md)
