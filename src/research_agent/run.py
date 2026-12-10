"""Run entry point: fetch Releases, run the branch graph, write the Report."""

import os
from contextlib import closing
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from research_agent.claims import DISCOVERY, BudgetHit, ClaimRecord, Failure, UsageRecord
from research_agent.graph import RUN_RECURSION_LIMIT, build_graph
from research_agent.highlights import make_highlights
from research_agent.ports import LLM, Release, Web
from research_agent.report import render_report
from research_agent.store import connect, replace_run
from research_agent.watch import Watch, default_end_date, in_window, window


@dataclass
class RunResult:
    report_md: str | None
    report_path: Path | None
    uncovered: list[tuple[str, str]]
    claims: list[ClaimRecord] = field(default_factory=list)
    failures: list[Failure] = field(default_factory=list)
    budget_hits: list[BudgetHit] = field(default_factory=list)
    usage: list[UsageRecord] = field(default_factory=list)


def run_watch(
    watch: Watch,
    *,
    llm: LLM,
    web: Web,
    reports_dir: Path,
    db_path: Path | None = None,
    end_date: date | None = None,
) -> RunResult:
    end_date = end_date or default_end_date()
    start, end = window(end_date, watch.window_days)
    releases: dict[str, list[Release]] = {}
    fetch_failures: list[Failure] = []
    for seed in watch.seeds:
        try:
            releases[seed] = [r for r in web.releases(seed, start) if in_window(r, start, end)]
        except Exception as exc:
            # no Releases, so no branch and no coverage; the Report names the Seed as failed
            releases[seed] = []
            fetch_failures.append(Failure(seed, type(exc).__name__, str(exc)))
    # a step limit raises GraphRecursionError here, before any Report is written
    final = build_graph(llm, web, watch.budget).invoke(
        {"releases": releases, "topic": watch.topic, "seeds": watch.seeds},
        {"recursion_limit": RUN_RECURSION_LIMIT},
    )
    # branches finish in any order; Watch-file order keeps the result stable
    order = {seed: i for i, seed in enumerate([*watch.seeds, DISCOVERY])}
    claims = sorted(final.get("claims", []), key=lambda c: order[c.branch])
    covered = {(c.branch, c.release_tag) for c in claims if c.status == "supported"}
    uncovered = [
        (seed, r.tag)
        for seed, rels in releases.items()
        for r in rels
        if (seed, r.tag) not in covered
    ]
    # same Watch-file order for failures, since branches finish in any order
    failures = sorted([*fetch_failures, *final.get("failures", [])], key=lambda f: order[f.branch])
    usage = final.get("usage", [])
    hits = sorted(final.get("budget_hits", []), key=lambda h: order[h.branch])
    # every Seed and Discovery failed: no Report is written and any earlier one stays
    if {f.branch for f in failures} >= set(order):
        return RunResult(None, None, uncovered, claims, failures, hits, usage)
    highlights, summary = make_highlights(llm, claims, usage)
    report_md = render_report(
        watch.name,
        end_date,
        releases,
        claims,
        uncovered,
        usage,
        failures,
        hits,
        {f.branch for f in fetch_failures},
        highlights,
        summary,
    )
    path = reports_dir / watch.name / f"{end_date.isoformat()}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(report_md)
    try:
        if db_path is None:
            os.replace(tmp, path)
        else:
            total = sum(len(rels) for rels in releases.values())
            # `with conn` rolls back on any error and commits on exit, after os.replace
            # shortcut: a crash between os.replace and the commit leaves the new file with the
            # old rows; re-running the same key repairs it
            with closing(connect(db_path)) as conn, conn:
                replace_run(
                    conn,
                    watch.name,
                    watch.topic,
                    end_date,
                    report_md,
                    claims,
                    usage,
                    total - len(uncovered),
                    total,
                )
                os.replace(tmp, path)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    return RunResult(report_md, path, uncovered, claims, failures, hits, usage)
