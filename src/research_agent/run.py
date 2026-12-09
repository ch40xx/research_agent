"""Run entry point. No model calls yet: it lists each Seed's Releases as uncovered."""

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from research_agent.ports import LLM, Release, Web
from research_agent.report import render_report
from research_agent.watch import Watch, default_end_date, in_window, window


@dataclass
class RunResult:
    report_md: str | None
    report_path: Path | None
    uncovered: list[tuple[str, str]]
    # element types arrive with the tickets that fill them (02b claims, 05 failures, 06 budget)
    claims: list = field(default_factory=list)
    failures: list = field(default_factory=list)
    budget_hits: list = field(default_factory=list)
    usage: list = field(default_factory=list)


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
    report_md = render_report(watch.name, end_date, releases)
    path = reports_dir / watch.name / f"{end_date.isoformat()}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report_md)
    uncovered = [(seed, r.tag) for seed, rels in releases.items() for r in rels]
    return RunResult(report_md, path, uncovered)
