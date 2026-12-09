"""SQLite store: one run per (watch, end_date); a re-run replaces the old rows."""

import json
import sqlite3
from dataclasses import asdict
from datetime import date
from pathlib import Path

from research_agent.claims import ClaimRecord, Draft, UsageRecord

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    watch TEXT NOT NULL,
    topic TEXT,                 -- null on rows stored before the column existed
    end_date TEXT NOT NULL,
    models TEXT NOT NULL,       -- json {role: [model, ...]}
    usage TEXT NOT NULL,        -- json list of per-call token counts and cost
    cost REAL,                  -- null when no call had a price
    coverage TEXT NOT NULL,     -- json {covered, total}; a Seed whose fetch failed adds nothing
    report_md TEXT NOT NULL,
    UNIQUE (watch, end_date)
);
-- one row per draft: a revised Claim is a new row with the next version; earlier drafts are
-- 'superseded'
CREATE TABLE IF NOT EXISTS claims (
    id INTEGER PRIMARY KEY,
    run INTEGER NOT NULL REFERENCES runs (id) ON DELETE CASCADE,
    claim_id TEXT NOT NULL,
    branch TEXT NOT NULL,
    version INTEGER NOT NULL,
    text TEXT NOT NULL,
    source_url TEXT NOT NULL,
    evidence TEXT NOT NULL,
    release_tag TEXT,
    status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS checks (
    claim INTEGER NOT NULL REFERENCES claims (id) ON DELETE CASCADE,
    "by" TEXT NOT NULL,
    result TEXT NOT NULL,
    reason TEXT NOT NULL
);
"""


def connect(path: str | Path) -> sqlite3.Connection:
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    # SQLite ignores ON DELETE CASCADE unless this is on; a re-run relies on it
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    # CREATE TABLE IF NOT EXISTS leaves a store from before `topic` without it
    if "topic" not in {r["name"] for r in conn.execute("PRAGMA table_info(runs)")}:
        conn.execute("ALTER TABLE runs ADD COLUMN topic TEXT")
    return conn


def replace_run(
    conn: sqlite3.Connection,
    watch: str,
    topic: str,
    end_date: date,
    report_md: str,
    claims: list[ClaimRecord],
    usage: list[UsageRecord],
    covered: int,
    total: int,
) -> None:
    """Delete the old run for this key and insert the new one. The caller owns the commit."""
    models: dict[str, list[str]] = {}
    for u in usage:
        models.setdefault(u.role, [])
        if u.model not in models[u.role]:
            models[u.role].append(u.model)
    costs = [u.est_cost_usd for u in usage if u.est_cost_usd is not None]
    conn.execute("DELETE FROM runs WHERE watch = ? AND end_date = ?", (watch, end_date.isoformat()))
    run_id = conn.execute(
        "INSERT INTO runs (watch, topic, end_date, models, usage, cost, coverage, report_md) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            watch,
            topic,
            end_date.isoformat(),
            json.dumps(models),
            json.dumps([asdict(u) for u in usage]),
            sum(costs) if costs else None,
            json.dumps({"covered": covered, "total": total}),
            report_md,
        ),
    ).lastrowid
    for c in claims:
        latest = Draft(c.version, c.text, c.source_url, c.evidence, c.release_tag)
        for d in [*c.earlier, latest]:
            row = conn.execute(
                "INSERT INTO claims (run, claim_id, branch, version, text, source_url, evidence, "
                "release_tag, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    run_id,
                    c.id,
                    c.branch,
                    d.version,
                    d.text,
                    d.source_url,
                    d.evidence,
                    d.release_tag,
                    c.status if d is latest else "superseded",
                ),
            ).lastrowid
            conn.executemany(
                'INSERT INTO checks (claim, "by", result, reason) VALUES (?, ?, ?, ?)',
                [(row, k.by, k.result, k.reason) for k in c.checks if k.version == d.version],
            )
