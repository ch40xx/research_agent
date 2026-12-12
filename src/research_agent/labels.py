"""Labelled set for the Critic eval: export, split, audit sample, agreement (ADR-0005).

Perturbing and blind labelling happen outside the CLI; this module only moves rows around.
"""

import json
import os
import random
import sqlite3
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from research_agent.claims import DISCOVERY
from research_agent.mcp_server import ro_uri

SEED = 0
AUDIT_PER_CLASS = 15
AUDIT_PASS = 27
AUDIT_RESULT = "audit_result.json"

Label = Literal["supported", "partly_supported", "unsupported"]


class LabelError(ValueError):
    pass


class Row(BaseModel):
    # forbid: a misspelt field would otherwise be dropped silently on the next rewrite
    model_config = ConfigDict(extra="forbid")

    id: str
    claim: str
    evidence: str
    model_label: Label | None = None
    human_label: Label | None = None
    label: Label | None = None
    label_source: Literal["model", "human"] | None = None
    perturbed: bool = False
    split: Literal["dev", "holdout"] | None = None
    # ADR-0023: the Release the Claim was filed under, and whether its Evidence is from that
    # Release's notes; rows made before this have neither and get no version allowance
    release_tag: str | None = None
    from_release_notes: bool = False


def read_rows(path: Path) -> list[Row]:
    rows = []
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(Row.model_validate_json(line))
        except ValidationError as exc:
            raise LabelError(
                f"{path}:{n}: {exc.errors()[0]['msg']} ({exc.errors()[0]['loc']})"
            ) from exc
    ids = [r.id for r in rows]
    if len(set(ids)) != len(ids):
        raise LabelError(f"{path}: duplicate row ids")
    return rows


def write_rows(path: Path, rows: list[Row]) -> None:
    # replace, not truncate: a crash mid-write must not lose labels people spent hours on
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text("".join(r.model_dump_json() + "\n" for r in rows))
    os.replace(tmp, path)


def export_drafts(db_path: Path, watch: str, out: Path, n: int = 100) -> int:
    if out.exists():
        raise LabelError(f"{out} exists; exporting over it would lose its labels")
    if not db_path.exists():
        raise LabelError(f"no store at {db_path}; run a Watch first")
    conn = sqlite3.connect(ro_uri(db_path), uri=True)
    try:
        found = conn.execute(
            "SELECT r.watch || '/' || r.end_date || '/' || c.claim_id, c.text, c.evidence, "
            "c.release_tag, c.source_url, c.branch "
            "FROM claims c JOIN runs r ON r.id = c.run "
            "WHERE r.watch = ? AND c.version = 1 ORDER BY 1",
            (watch,),
        ).fetchall()
    finally:
        conn.close()
    if not found:
        raise LabelError(f"no stored claims for watch {watch!r}")
    picked = sorted(random.Random(SEED).sample(found, min(n, len(found))))
    # the store keeps no Release title, so the tag alone stands for the Release; a Seed Claim
    # sourced from a Release page had its Evidence checked against that Release's notes
    write_rows(
        out,
        [
            Row(
                id=i,
                claim=c,
                evidence=e,
                release_tag=tag,
                from_release_notes=branch != DISCOVERY and "/releases/tag/" in url,
            )
            for i, c, e, tag, url, branch in picked
        ],
    )
    return len(picked)


def resolve(rows: list[Row]) -> None:
    """The human label wins over the model's; every row ends with a label and its source."""
    for r in rows:
        r.label, r.label_source = (
            (r.human_label, "human")
            if r.human_label
            else (r.model_label, "model" if r.model_label else None)
        )


def assign_splits(rows: list[Row]) -> None:
    """Unsplit rows only, so rows already in dev or holdout never move.

    Per label, so the not-supported share stays about equal in both splits.
    """
    resolve(rows)
    if unlabelled := [r.id for r in rows if r.label is None]:
        raise LabelError(f"{len(unlabelled)} rows have no label yet, e.g. {unlabelled[0]}")
    for label in sorted({r.label for r in rows}):
        todo = sorted((r for r in rows if r.label == label and r.split is None), key=lambda r: r.id)
        random.Random(SEED).shuffle(todo)
        for i, r in enumerate(todo):
            r.split = "dev" if i < len(todo) // 3 else "holdout"


def audit_sample(rows: list[Row], split: Literal["dev", "holdout"] | None = None) -> list[Row]:
    """15 rows the model called supported and 15 it did not, by model label alone.

    Rows with a human label are out of the pool: a repeat audit after a failed one must be blind.
    With a split, only rows in it are drawn, so the audit certifies the rows a gate is scored on.
    """
    rows = [r for r in rows if not r.human_label and (split is None or r.split == split)]
    where = f"the {split} split" if split else "the set"
    picked = []
    for name, in_class in (
        ("supported", lambda r: r.model_label == "supported"),
        ("not supported", lambda r: r.model_label not in (None, "supported")),
    ):
        pool = sorted((r for r in rows if in_class(r)), key=lambda r: r.id)
        if len(pool) < AUDIT_PER_CLASS:
            raise LabelError(
                f"audit needs {AUDIT_PER_CLASS} rows the model labelled {name}; "
                f"{where} has {len(pool)}"
            )
        picked += random.Random(SEED).sample(pool, AUDIT_PER_CLASS)
    return picked


def write_audit(path: Path, rows: list[Row]) -> None:
    # no model_label here: the human must label blind
    path.write_text(
        "".join(
            json.dumps({"id": r.id, "claim": r.claim, "evidence": r.evidence, "human_label": ""})
            + "\n"
            for r in rows
        )
    )


def read_audit(path: Path) -> dict[str, Label]:
    out: dict[str, Label] = {}
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("human_label") not in ("supported", "partly_supported", "unsupported"):
            raise LabelError(
                f"{path}:{n}: human_label must be supported, partly_supported or unsupported"
            )
        out[row["id"]] = row["human_label"]
    return out


def agreement(pairs: list[tuple[str, Label | None, Label]]) -> dict:
    """(id, model, human) triples compared as supported vs not; partly supported is not."""
    bad = [i for i, model, human in pairs if (model == "supported") != (human == "supported")]
    agreed = len(pairs) - len(bad)
    return {
        "agreed": agreed,
        "total": len(pairs),
        "passed": len(pairs) == 2 * AUDIT_PER_CLASS and agreed >= AUDIT_PASS,
        "disagreements": bad,
    }


def agree(set_path: Path, audit_path: Path) -> dict:
    rows = read_rows(set_path)
    by_id = {r.id: r for r in rows}
    human = read_audit(audit_path)
    if unknown := [i for i in human if i not in by_id]:
        raise LabelError(f"audit ids not in the set: {unknown[:3]}")
    if blind := [i for i in human if by_id[i].model_label is None]:
        raise LabelError(f"rows without a model label cannot be audited: {blind[:3]}")
    result = agreement([(i, by_id[i].model_label, h) for i, h in human.items()])
    for i, h in human.items():
        by_id[i].human_label = h
    resolve(rows)
    write_rows(set_path, rows)
    (set_path.parent / AUDIT_RESULT).write_text(json.dumps(result, indent=2) + "\n")
    return result
