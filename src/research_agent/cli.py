import argparse
import json
import logging
import os
import sqlite3
import sys
from datetime import date
from pathlib import Path

import openai
from langgraph.errors import GraphRecursionError

from research_agent import evals, labels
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
    exp = sub.add_parser("export", help="sample stored first drafts into a labelled-set file")
    exp.add_argument("--watch", required=True)
    exp.add_argument("--out", type=Path, required=True)
    exp.add_argument("--n", type=int, default=100)
    lab = sub.add_parser("labels", help="split, audit and check the labelled set").add_subparsers(
        dest="labels_command", required=True
    )
    lab.add_parser("split", help="give unsplit rows dev or holdout").add_argument("file", type=Path)
    aud = lab.add_parser("audit", help="write the 30-row blind audit file")
    aud.add_argument("file", type=Path)
    aud.add_argument("--out", type=Path, required=True)
    aud.add_argument("--split", choices=["dev", "holdout"])
    agr = lab.add_parser("agree", help="copy human labels in and write audit_result.json")
    agr.add_argument("file", type=Path)
    agr.add_argument("audit", type=Path)
    ev = sub.add_parser("eval", help="measure the Critic or release coverage").add_subparsers(
        dest="eval_command", required=True
    )
    crit = ev.add_parser("critic", help="false-accept and false-reject rates per model")
    crit.add_argument("--set", type=Path, required=True, dest="set_path")
    crit.add_argument("--split", choices=["dev", "holdout"], required=True)
    crit.add_argument("--models", required=True, help="comma-separated: name or provider:name")
    crit_tape = crit.add_mutually_exclusive_group()
    crit_tape.add_argument("--record", type=Path, metavar="DIR")
    crit_tape.add_argument("--replay", type=Path, metavar="DIR")
    ev.add_parser("recall", help="release coverage from stored runs").add_argument(
        "--watch", required=True
    )
    args = parser.parse_args(argv)
    db_path = Path(os.environ.get("RESEARCH_AGENT_DB", "data/research_agent.sqlite"))
    if args.command in ("export", "labels"):
        return run_labels(args, db_path)
    if args.command == "eval":
        return run_eval(args, db_path)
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


def run_labels(args: argparse.Namespace, db_path: Path) -> int:
    try:
        if args.command == "export":
            n = labels.export_drafts(db_path, args.watch, args.out, args.n)
            print(f"wrote {n} rows to {args.out}")
        elif args.labels_command == "split":
            rows = labels.read_rows(args.file)
            labels.assign_splits(rows)
            labels.write_rows(args.file, rows)
            print(f"split {len(rows)} rows: {sum(r.split == 'dev' for r in rows)} dev")
        elif args.labels_command == "audit":
            labels.write_audit(
                args.out, labels.audit_sample(labels.read_rows(args.file), args.split)
            )
            print(f"wrote {2 * labels.AUDIT_PER_CLASS} rows to {args.out}")
        else:
            result = labels.agree(args.file, args.audit)
            print(f"agreed {result['agreed']} of {result['total']}: passed={result['passed']}")
    except (labels.LabelError, sqlite3.Error, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


def run_eval(args: argparse.Namespace, db_path: Path) -> int:
    try:
        if args.eval_command == "recall":
            print(evals.run_recall_eval(db_path, args.watch))
            return 0
        models = [m.strip() for m in args.models.split(",") if m.strip()]
        if args.replay:
            llm = ReplayLLM(args.replay, key=evals.eval_key)
        else:
            llm = evals.ModelRouter(models)
            if args.record:
                llm = RecordingLLM(llm, args.record, key=evals.eval_key)
        # a resume file only for live runs: a recorder rewrites its tape from empty, so resuming
        # a recording would drop the rows already taped
        live = not (args.record or args.replay)
        path = evals.run_critic_eval(
            args.set_path,
            args.split,
            models,
            llm,
            meta=evals.provenance(models, digests=not args.replay),
            checkpoint=evals.DEFAULT_RESULTS_DIR / f"critic-{args.split}.checkpoint.jsonl"
            if live
            else None,
        )
    except (
        labels.LabelError,
        ValueError,
        openai.OpenAIError,
        ReplayMiss,
        sqlite3.Error,
        OSError,
    ) as exc:
        # a rate-limited free model lands here; rerunning resumes from the checkpoint
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(path)
    return 0
