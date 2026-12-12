import os
import subprocess
from datetime import UTC, date, datetime
from pathlib import Path

from research_agent.claims import Verdict
from research_agent.ports import ChatResult, Release, ToolCall, WebError
from research_agent.run import run_watch
from research_agent.watch import Watch

ROOT = Path(__file__).resolve().parents[3]
BODY = "Added async support for checkpoints. Fixed a bug in the router."
EV = "Added async support for checkpoints"


def rel(seed, tag="v1"):
    return Release(
        tag=tag,
        url=f"https://github.com/{seed}/releases/tag/{tag}",
        published_at=datetime(2026, 12, 3, tzinfo=UTC),
        body=BODY,
        draft=False,
        prerelease=False,
    )


class FakeWeb:
    def __init__(self, releases):
        self.r = releases

    def releases(self, seed, since):
        v = self.r.get(seed, [])
        if isinstance(v, Exception):
            raise v
        return v

    def fetch(self, url):
        raise AssertionError("no fetch")

    def search(self, q):
        raise AssertionError("no search")


def res(text="", calls=()):
    return ChatResult(
        text=text,
        tool_calls=list(calls),
        parsed=None,
        model="m",
        input_tokens=10,
        output_tokens=5,
        est_cost_usd=None,
    )


def claim(text, seed, tag="v1", ev=EV):
    return {
        "id": None,
        "text": text,
        "source_url": f"https://github.com/{seed}/releases/tag/{tag}",
        "evidence": ev,
        "release_tag": tag,
    }


def submit(*cs):
    return res(calls=[ToolCall(id="c", name="submit_claims", arguments={"claims": list(cs)})])


class LLM:
    def __init__(self, researcher, discovery_down=False):
        self.researcher, self.turns, self.calls = researcher, {}, []
        self.discovery_down = discovery_down

    def chat(self, *, branch, role, messages, tools=None, schema=None):
        if branch == "discovery" and role == "researcher":
            if self.discovery_down:
                raise ConnectionError("down")
            # slice 09 added the branch; these older tests are about Seeds, so it finds nothing
            return res(calls=[ToolCall(id="d", name="submit_claims", arguments={"claims": []})])
        self.calls.append((branch, role))
        if role == "critic":
            r = res()
            r.parsed = Verdict(verdict="supported", reason="ok")
            return r
        n = self.turns[branch] = self.turns.get(branch, 0) + 1
        return self.researcher(branch, n)


def go(tmp_path, llm, releases, seeds):
    w = Watch(name="w1", topic="t", seeds=list(seeds))
    return run_watch(
        w,
        llm=llm,
        web=FakeWeb(releases),
        reports_dir=tmp_path / "reports",
        end_date=date(2026, 12, 6),
    )


def go_none(tmp_path, llm, rels, seeds):
    # spec: report_md is str | None, but also "no Report written"; accept None or a raise
    try:
        r = go(tmp_path, llm, rels, seeds)
    except Exception:
        return None
    assert r.report_md is None and r.report_path is None
    return r


def good(b, n):
    return submit(claim(f"claim-{b}", b)) if n == 1 else res("d")


def sec(md, seed):
    s = md.index(f"## {seed}\n")
    rest = md[s + 3 :]
    ends = [rest.find(m) for m in ("\n## ", "\n---") if rest.find(m) >= 0]
    return md[s : s + 3 + min(ends)]


class Boom(Exception):
    pass


AB = ("o/a", "o/b")


def test_releases_fetch_fails_others_report(tmp_path):
    llm = LLM(good)
    rels = {"o/a": WebError("rate_limit", "slow down"), "o/b": [rel("o/b")]}
    r = go(tmp_path, llm, rels, AB)
    md = r.report_md
    assert "Releases could not be fetched (see Failed)." in sec(md, "o/a")
    assert "claim-o/b" in md
    assert "### Failed\n- o/a: WebError" in md
    assert [(f.branch, f.kind) for f in r.failures] == [("o/a", "WebError")]
    assert {c[0] for c in llm.calls} == {"o/b"}  # no branch for failed seed
    assert r.report_path.exists()


def test_failed_fetch_seed_excluded_from_coverage(tmp_path):
    rels = {"o/a": WebError("x", "y"), "o/b": [rel("o/b")]}
    r = go(tmp_path, LLM(good), rels, AB)
    assert all(s != "o/a" for s, _ in r.uncovered)
    assert "o/a v" not in r.report_md.split("\n---\n")[-1]


def test_non_web_error_in_releases_also_fails_seed(tmp_path):
    rels = {"o/a": Boom("x"), "o/b": [rel("o/b")]}
    r = go(tmp_path, LLM(good), rels, AB)
    assert [(f.branch, f.kind) for f in r.failures] == [("o/a", "Boom")]
    assert "claim-o/b" in r.report_md


def test_no_releases_section_and_no_branch(tmp_path):
    llm = LLM(good)
    r = go(tmp_path, llm, {"o/a": [rel("o/a")], "o/b": []}, AB)
    assert "No Releases this week." in sec(r.report_md, "o/b")
    assert {c[0] for c in llm.calls} == {"o/a"}
    assert r.failures == []


def test_researcher_error_keeps_supported_claims(tmp_path):
    def researcher(b, n):
        if b == "o/b":
            return good(b, n)
        if n == 1:
            # bad claim forces a revision round, whose model call raises
            return submit(claim("kept", b), claim("bad", b, ev="invented"))
        raise Boom("model died")

    r = go(tmp_path, LLM(researcher), {"o/a": [rel("o/a")], "o/b": [rel("o/b")]}, AB)
    # 1st reply claim is critic-checked; then researcher raises on a later turn
    assert [(f.branch, f.kind) for f in r.failures] == [("o/a", "Boom")]
    assert "- kept (" in r.report_md
    assert "### Failed\n- o/a: Boom" in r.report_md
    assert [c.status for c in r.claims if c.branch == "o/a"] and "supported" in [
        c.status for c in r.claims if c.branch == "o/a"
    ]


def test_failed_branch_does_not_erase_other_claims(tmp_path):
    def researcher(b, n):
        if b == "o/a":
            raise Boom("x")
        return good(b, n)

    rels = {"o/a": [rel("o/a")], "o/b": [rel("o/b")]}
    r = go(tmp_path, LLM(researcher), rels, AB)
    assert "- claim-o/b (" in r.report_md
    assert [c.id for c in r.claims] == ["o/b-1"]


def test_error_kind_is_class_name(tmp_path):
    class WeirdKind(ValueError):
        pass

    def researcher(b, n):
        if b == "o/a":
            raise WeirdKind("m")
        return good(b, n)

    r = go(tmp_path, LLM(researcher), {"o/a": [rel("o/a")], "o/b": [rel("o/b")]}, AB)
    assert r.failures[0].kind == "WeirdKind"


def test_all_seeds_failed_no_report(tmp_path):
    rels = {"o/a": WebError("x", "y"), "o/b": WebError("x", "y")}
    go_none(tmp_path, LLM(good, discovery_down=True), rels, AB)
    assert not (tmp_path / "reports" / "w1" / "2026-12-06.md").exists()


def test_all_branches_fail_no_report(tmp_path):
    def researcher(b, n):
        raise Boom("x")

    rels = {"o/a": [rel("o/a")], "o/b": [rel("o/b")]}
    go_none(tmp_path, LLM(researcher, discovery_down=True), rels, AB)


def test_all_failed_keeps_earlier_report(tmp_path):
    go(tmp_path, LLM(good), {"o/a": [rel("o/a")]}, ("o/a",))
    p = tmp_path / "reports" / "w1" / "2026-12-06.md"
    before = p.read_text()
    go_none(tmp_path, LLM(good, discovery_down=True), {"o/a": WebError("x", "y")}, ("o/a",))
    assert p.read_text() == before


def test_one_failed_one_quiet_still_reports(tmp_path):
    # a no-Release Seed is not a failure, so a Report is written
    rels = {"o/a": WebError("x", "y"), "o/b": []}
    r = go(tmp_path, LLM(good), rels, AB)
    assert r.report_md and "No Releases this week." in r.report_md


def test_cli_all_seeds_fail_exits_nonzero(tmp_path):
    w = tmp_path / "w.toml"
    w.write_text('name = "w1"\ntopic = "t"\nseeds = ["o/a"]\n')
    env = {**os.environ, "HTTPS_PROXY": "http://127.0.0.1:1", "HTTP_PROXY": "http://127.0.0.1:1"}
    env.pop("GITHUB_TOKEN", None)
    p = subprocess.run(
        [
            "uv",
            "run",
            "--project",
            str(ROOT),
            "research-agent",
            "run",
            str(w),
            "--end-date",
            "2026-12-06",
        ],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env=env,
        timeout=120,
    )
    assert p.returncode != 0
    assert not (tmp_path / "reports" / "w1" / "2026-12-06.md").exists()


def test_coverage_and_uncovered_list(tmp_path):
    def researcher(b, n):
        return submit(claim("only the first", b, "v1")) if n == 1 else res("d")

    rels = {"o/a": [rel("o/a", "v1"), rel("o/a", "v2")], "o/b": [rel("o/b", "v1")]}
    r = go(tmp_path, LLM(researcher), rels, AB)
    assert sorted(r.uncovered) == [("o/a", "v2")]
    assert "### Uncovered Releases\n- o/a v2" in r.report_md
    assert "o/a v1" not in r.report_md and "o/b v1" not in r.report_md


def test_unsupported_claim_does_not_cover(tmp_path):
    def researcher(b, n):
        return submit(claim("bad", b, ev="invented text")) if n == 1 else res("d")

    r = go(tmp_path, LLM(researcher), {"o/a": [rel("o/a")]}, ("o/a",))
    assert r.uncovered == [("o/a", "v1")]


def test_everything_covered_omits_heading(tmp_path):
    r = go(tmp_path, LLM(good), {"o/a": [rel("o/a")]}, ("o/a",))
    assert r.uncovered == [] and "### Uncovered Releases" not in r.report_md


def test_failed_branch_uncovered_when_claims_unsupported(tmp_path):
    def researcher(b, n):
        raise Boom("x")

    rels = {"o/a": [rel("o/a")], "o/b": [rel("o/b")]}
    r = go(tmp_path, LLM(lambda b, n: good(b, n) if b == "o/b" else researcher(b, n)), rels, AB)
    # a failed branch still has Releases, so they count as uncovered
    assert ("o/a", "v1") in r.uncovered
