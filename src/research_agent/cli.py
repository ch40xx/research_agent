import argparse
import logging
import os
import sqlite3
import sys
from datetime import date
from pathlib import Path

from langgraph.errors import GraphRecursionError

from research_agent.ports import LLMPort
from research_agent.run import run_watch
from research_agent.watch import WatchFileError, load_watch
from research_agent.web import GitHubWeb


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="research-agent", description="Weekly Watch agent.")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run a Watch and write its Report")
    run.add_argument("watch_file", type=Path)
    run.add_argument("--end-date", type=date.fromisoformat, metavar="YYYY-MM-DD")
    args = parser.parse_args(argv)
    # the guard_rejected lines and llm call records are only visible at INFO
    logging.basicConfig(level=logging.INFO, format="%(name)s %(message)s")

    try:
        watch = load_watch(args.watch_file)
        result = run_watch(
            watch,
            llm=LLMPort(),
            web=GitHubWeb(),
            reports_dir=Path("reports"),
            db_path=Path(os.environ.get("RESEARCH_AGENT_DB", "data/research_agent.sqlite")),
            end_date=args.end_date,
        )
    except (WatchFileError, GraphRecursionError, sqlite3.Error, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if result.report_md is None:
        failed = ", ".join(f"{f.branch} ({f.kind})" for f in result.failures)
        print(f"error: every Seed failed: {failed}", file=sys.stderr)
        return 1
    print(result.report_path)
    return 0
