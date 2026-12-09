import argparse
import logging
import os
import sqlite3
import sys
from datetime import date
from pathlib import Path

from langgraph.errors import GraphRecursionError

from research_agent.mcp_server import serve
from research_agent.ports import LLMPort
from research_agent.replay import RecordingLLM, RecordingWeb, ReplayLLM, ReplayMiss, ReplayWeb
from research_agent.run import run_watch
from research_agent.watch import WatchFileError, load_watch
from research_agent.web import GitHubWeb


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="research-agent", description="Weekly Watch agent.")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run a Watch and write its Report")
    run.add_argument("watch_file", type=Path)
    run.add_argument("--end-date", type=date.fromisoformat, metavar="YYYY-MM-DD")
    tape = run.add_mutually_exclusive_group()
    tape.add_argument("--record", type=Path, metavar="DIR", help="save LLM and web responses")
    tape.add_argument("--replay", type=Path, metavar="DIR", help="serve recorded responses offline")
    sub.add_parser("mcp", help="serve the stored Reports and Claims read-only over stdio")
    args = parser.parse_args(argv)
    db_path = Path(os.environ.get("RESEARCH_AGENT_DB", "data/research_agent.sqlite"))
    if args.command == "mcp":
        serve(db_path)  # sets up its own stderr logging
        return 0
    # the guard_rejected lines and llm call records are only visible at INFO
    logging.basicConfig(level=logging.INFO, format="%(name)s %(message)s")

    try:
        watch = load_watch(args.watch_file)
        if args.replay:
            # no real client is built, so a replay needs no keys and cannot reach the network
            llm, web = ReplayLLM(args.replay), ReplayWeb(args.replay)
        else:
            llm, web = LLMPort(), GitHubWeb()
            if args.record:
                llm, web = RecordingLLM(llm, args.record), RecordingWeb(web, args.record)
        result = run_watch(
            watch,
            llm=llm,
            web=web,
            reports_dir=Path("reports"),
            db_path=db_path,
            end_date=args.end_date,
        )
    except (WatchFileError, GraphRecursionError, ReplayMiss, sqlite3.Error, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if result.report_md is None:
        failed = ", ".join(f"{f.branch} ({f.kind})" for f in result.failures)
        print(f"error: every Seed failed: {failed}", file=sys.stderr)
        return 1
    print(result.report_path)
    return 0
