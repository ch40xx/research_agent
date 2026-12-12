"""Critic eval and recall eval (ADR-0004, ADR-0005, ADR-0011). Every run writes a results file."""

import hashlib
import json
import sqlite3
import subprocess
import sys
import time
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import httpx

from research_agent import labels
from research_agent.agents import CRITIC_SYSTEM, critic_messages
from research_agent.claims import Verdict
from research_agent.config import LOCAL_BASE_URL, spec_config
from research_agent.guard import missing_numbers
from research_agent.llm.client import LLMClient, client_for_model
from research_agent.mcp_server import ro_uri

# temperature 0 alone is not repeatable across Ollama sessions (Project 1 ADR 0013)
SEED = 0
PARSE_FAILURE = "parse_failure"
DEFAULT_RESULTS_DIR = Path("evals/results")


class EvalError(labels.LabelError):
    pass


def eval_key(branch: str, role: str) -> str:
    """Replay key `eval|<model>|<row id>`: the row id rides as branch, the model as role."""
    return f"eval|{role}|{branch}"


class ModelRouter:
    """LLM port for the eval; `role` carries the model spec so one tape serves every model."""

    def __init__(self, models: list[str]):
        self._clients: dict[str, LLMClient] = {m: client_for_model(m) for m in models}

    def chat(self, *, branch, role, messages, tools=None, schema=None):
        return self._clients[role].chat(messages, tools, schema=schema, seed=SEED)


def prompt_sha256() -> str:
    return hashlib.sha256(
        (CRITIC_SYSTEM + json.dumps(Verdict.model_json_schema())).encode()
    ).hexdigest()


def rate(k: int, n: int) -> dict:
    return {"k": k, "n": n, "rate": k / n if n else None}


def score(pairs: list[tuple[str, str]]) -> dict:
    """(label, outcome) pairs. Partly supported counts as not supported on both sides, and a
    parse failure is wrong in both rates: a false accept on a not-supported row, a false reject
    on a supported row."""
    negatives = [o for label, o in pairs if label != "supported"]
    positives = [o for label, o in pairs if label == "supported"]
    return {
        "false_accept": rate(
            sum(o in ("supported", PARSE_FAILURE) for o in negatives), len(negatives)
        ),
        "false_reject": rate(sum(o != "supported" for o in positives), len(positives)),
        "parse_failures": sum(o == PARSE_FAILURE for _, o in pairs),
    }


def judge_row(llm, model: str, row: labels.Row) -> str:
    # a model error propagates: it aborts the run so the checkpoint resumes it, instead of
    # silently scoring a rate-limited free model as wrong
    result = llm.chat(
        branch=row.id,
        role=model,
        messages=critic_messages(row.claim, row.evidence),
        schema=Verdict,
    )
    return result.parsed.verdict if isinstance(result.parsed, Verdict) else PARSE_FAILURE


def run_rows(
    keys: list[str],
    make_row: Callable[[str], dict],
    checkpoint: Path | None,
    stamp: str,
    what: str,
) -> list[dict]:
    """Rows in `keys` order. Each finished row is appended to `checkpoint` at once, so a stopped
    run (a free model's rate cap) keeps its work and a rerun does only what is left. Rows
    stamped with another prompt hash are ignored, so a prompt edit never reuses old outcomes.
    Adapted from Project 1's run_rows."""
    done: dict[str, dict] = {}
    if checkpoint and checkpoint.exists():
        for line in checkpoint.read_text().splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue  # a hard kill tore the last line; that row runs again
            if row.get("stamp") == stamp:
                done[row["key"]] = row
    todo = [k for k in keys if k not in done]
    if checkpoint:
        checkpoint.parent.mkdir(parents=True, exist_ok=True)
    out = checkpoint.open("a") if checkpoint else None
    t0 = time.perf_counter()
    try:
        for i, key in enumerate(todo, 1):
            row = {**make_row(key), "key": key, "stamp": stamp}
            done[key] = row
            if out:
                out.write(json.dumps(row) + "\n")
                out.flush()
            if i == 1 or i % 10 == 0 or i == len(todo):
                print(
                    f"{what} {len(keys) - len(todo) + i}/{len(keys)}  "
                    f"{(time.perf_counter() - t0) / 60:.1f} min",
                    file=sys.stderr,
                    flush=True,
                )
    finally:
        if out:
            out.close()
    return [done[k] for k in keys]


def headline_blockers(set_path: Path) -> list[str]:
    """No headline number without a passed audit of the model labels (ADR-0005)."""
    path = set_path.parent / labels.AUDIT_RESULT
    if not path.exists():
        return [f"no {labels.AUDIT_RESULT} next to the set: run `labels agree`"]
    audit = json.loads(path.read_text())
    if not audit.get("passed"):
        return [
            f"label audit failed: {audit.get('agreed')} of {audit.get('total')} agree, "
            f"need {labels.AUDIT_PASS} of {2 * labels.AUDIT_PER_CLASS}"
        ]
    return []


def _git(*cmd: str) -> str:
    return subprocess.run(("git", *cmd), capture_output=True, text=True, check=False).stdout.strip()


def git_state() -> dict:
    # list the files, not just a flag: a dirty tree only matters if code changed
    changed = [line.split(maxsplit=1)[1] for line in _git("status", "--porcelain").splitlines()]
    return {"commit": _git("rev-parse", "HEAD"), "dirty": bool(changed), "dirty_files": changed}


def model_digest(spec: str) -> str | None:
    """Ollama only: the digest pins the exact weights, a tag like qwen3.5:9b can be re-pulled."""
    cfg = spec_config(spec)
    if cfg.base_url != LOCAL_BASE_URL:
        return None
    try:
        tags = httpx.get(LOCAL_BASE_URL.removesuffix("/v1") + "/api/tags", timeout=5).json()
    except (httpx.HTTPError, ValueError):
        return None
    return next(
        (m["digest"] for m in tags.get("models", []) if m["name"] in (spec, f"{spec}:latest")), None
    )


def provenance(models: list[str], digests: bool = True) -> dict:
    """`digests` off for a replay, which must stay offline."""
    doc: dict = {"git": git_state()}
    if digests:
        doc["model_digests"] = {m: model_digest(m) for m in models}
    return doc


def _write_results(results_dir: Path, name: str, doc: dict) -> Path:
    results_dir.mkdir(parents=True, exist_ok=True)
    path = results_dir / name
    path.write_text(json.dumps(doc, indent=2) + "\n")
    return path


def _stamp_utc() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def run_critic_eval(
    set_path: Path,
    split: str,
    models: list[str],
    llm,
    results_dir: Path = DEFAULT_RESULTS_DIR,
    meta: dict | None = None,
    checkpoint: Path | None = None,
) -> Path:
    rows = labels.read_rows(set_path)
    labels.resolve(rows)
    rows = [r for r in rows if r.split == split]
    if not rows:
        raise EvalError(f"{set_path} has no rows in split {split!r}; run `labels split`")
    if unlabelled := [r.id for r in rows if r.label is None]:
        raise EvalError(f"{len(unlabelled)} {split} rows have no label, e.g. {unlabelled[0]}")
    by_id = {r.id: r for r in rows}
    stamp = prompt_sha256()
    # the pipeline's guard runs this rule before the Critic (ADR-0022); failing rows skip the
    # checkpointed loop, which is why the checkpoint stamp needs no change
    # a row gets its Release's version only when its Evidence is from those notes (ADR-0023)
    rejected = {
        r.id
        for r in rows
        if missing_numbers(
            r.claim, r.evidence, (r.release_tag or "") if r.from_release_notes else ""
        )
    }
    judged = [r.id for r in rows if r.id not in rejected]
    pre_check = {
        "rejected": len(rejected),
        "rejected_supported": sum(r.id in rejected and r.label == "supported" for r in rows),
    }
    per_model = {}
    for model in models:
        done = run_rows(
            judged,
            lambda key, m=model: {"outcome": judge_row(llm, m, by_id[key])},
            checkpoint_for(checkpoint, model),
            stamp,
            f"critic {model}",
        )
        by_key = {o["key"]: o["outcome"] for o in done}
        outcomes = ["unsupported" if r.id in rejected else by_key[r.id] for r in rows]
        per_model[model] = {
            **score([(r.label, o) for r, o in zip(rows, outcomes, strict=True)]),
            # ADR-0005: a Claude Critic grading Claude-written text overstates agreement
            "claude_critic": "claude" in model.lower(),
        }
    blockers = headline_blockers(set_path)
    supported = sum(r.label == "supported" for r in rows)
    doc = {
        "kind": "critic",
        "timestamp": _stamp_utc(),
        "split": split,
        "set": str(set_path),
        "models": models,
        "sizes": {
            "rows": len(rows),
            "supported": supported,
            "not_supported": len(rows) - supported,
        },
        "label_sources": dict(Counter(r.label_source for r in rows)),
        "pre_check": pre_check,
        "seed": SEED,
        "prompt_sha256": stamp,
        # false-accept first: leniency is the failure that lets false Claims into Reports
        "headline": None
        if blockers
        else {m: {"false_accept": v["false_accept"]} for m, v in per_model.items()},
        "reason": "; ".join(blockers) or None,
        "results": per_model,
        **(meta or {}),
    }
    path = _write_results(results_dir, f"critic-{split}-{doc['timestamp']}.json", doc)
    for model in models:
        if cp := checkpoint_for(checkpoint, model):
            cp.unlink(missing_ok=True)
    return path


def checkpoint_for(checkpoint: Path | None, model: str) -> Path | None:
    # one file per model: row ids repeat across models
    if checkpoint is None:
        return None
    return checkpoint.with_name(
        f"{checkpoint.stem}-{model.replace('/', '_').replace(':', '_')}.jsonl"
    )


def run_recall_eval(db_path: Path, watch: str, results_dir: Path = DEFAULT_RESULTS_DIR) -> Path:
    if not db_path.exists():
        raise EvalError(f"no store at {db_path}; run a Watch first")
    conn = sqlite3.connect(ro_uri(db_path), uri=True)
    try:
        stored = conn.execute(
            "SELECT end_date, coverage FROM runs WHERE watch = ? ORDER BY end_date", (watch,)
        ).fetchall()
    finally:
        conn.close()
    if not stored:
        raise EvalError(f"no stored runs for watch {watch!r}")
    runs = []
    for end_date, raw in stored:
        c = json.loads(raw)
        runs.append(
            {"end_date": end_date, **c, "rate": c["covered"] / c["total"] if c["total"] else None}
        )
    doc = {
        "kind": "recall",
        "timestamp": _stamp_utc(),
        "watch": watch,
        "runs": runs,
        # pooled over Releases, so a quiet week weighs by its size, not as a whole run
        "pooled": rate(sum(r["covered"] for r in runs), sum(r["total"] for r in runs)),
        "git": git_state(),
    }
    return _write_results(results_dir, f"recall-{watch}-{doc['timestamp']}.json", doc)
