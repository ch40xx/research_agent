"""Run entry point: fetch Releases, run the branch graph, write the Report."""

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from research_agent.claims import ClaimRecord, Failure, UsageRecord
from research_agent.graph import RUN_RECURSION_LIMIT, build_graph
from research_agent.ports import LLM, Release, Web
from research_agent.report import render_report
from research_agent.watch import Watch, default_end_date, in_window, window


@dataclass
class RunResult:
    report_md: str | None
    report_path: Path | None
    uncovered: list[tuple[str, str]]
    claims: list[ClaimRecord] = field(default_factory=list)
    failures: list[Failure] = field(default_factory=list)
    # the element type arrives with ticket 06
    budget_hits: list = field(default_factory=list)
    usage: list[UsageRecord] = field(default_factory=list)


def run_watch(
    watch: Watch, *, llm: LLM, web: Web, reports_dir: Path, end_date: date | None = None
) -> RunResult:
    end_date = end_date or default_end_date()
    start, end = window(end_date, watch.window_days)
    # a WebError here ends the run; ticket 05 isolates it per Seed
    releases: dict[str, list[Release]] = {
        seed: [r for r in web.releases(seed, start) if in_window(r, start, end)]
        for seed in watch.seeds
    }
    # a step limit raises GraphRecursionError here, before any Report is written
    final = build_graph(llm, web).invoke(
        {"releases": releases}, {"recursion_limit": RUN_RECURSION_LIMIT}
    )
    # branches finish in any order; Watch-file order keeps the result stable
    order = {seed: i for i, seed in enumerate(watch.seeds)}
    claims = sorted(final.get("claims", []), key=lambda c: order[c.branch])
    covered = {(c.branch, c.release_tag) for c in claims if c.status == "supported"}
    uncovered = [
        (seed, r.tag)
        for seed, rels in releases.items()
        for r in rels
        if (seed, r.tag) not in covered
    ]
    usage = final.get("usage", [])
    report_md = render_report(watch.name, end_date, releases, claims, uncovered, usage)
    path = reports_dir / watch.name / f"{end_date.isoformat()}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report_md)
    return RunResult(report_md, path, uncovered, claims, final.get("failures", []), usage=usage)
