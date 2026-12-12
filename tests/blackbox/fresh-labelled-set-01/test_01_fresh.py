"""Fresh labelled set, slice 01: `labels audit --split`. CLI only."""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SUP, PART, UNS = "supported", "partly_supported", "unsupported"
DEV_BASE = 5000  # dev ids start here so id number tells the split


def cli(cwd, *args):
    return subprocess.run(
        ["uv", "run", "--project", str(ROOT), "research-agent", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=120,
    )


def read(p):
    return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]


def write(p, rows):
    Path(p).write_text("\n".join(json.dumps(r) for r in rows) + "\n")


def mk(i, label, split, **kw):
    r = {
        "id": f"w/2026-12-06/c{i}",
        "claim": f"claim {i}",
        "evidence": f"ev {i}",
        "model_label": label,
        "human_label": None,
        "label": label,
        "label_source": "model",
        "perturbed": False,
        "split": split,
    }
    r.update(kw)
    return r


def num(r):
    return int(r["id"].split("/")[-1][1:])


def rows_for(split, base, ns, nu, part=0):
    return (
        [mk(base + i, SUP, split) for i in range(ns)]
        + [mk(base + 100 + i, PART, split) for i in range(part)]
        + [mk(base + 200 + i, UNS, split) for i in range(nu - part)]
    )


def audit(d, rows, *args):
    write(d / "set.jsonl", rows)
    return cli(d, "labels", "audit", "set.jsonl", "--out", "audit.jsonl", *args)


def test_holdout_only_15_each(tmp_path):
    rows = rows_for("dev", DEV_BASE, 20, 20) + rows_for("holdout", 0, 20, 20)
    p = audit(tmp_path, rows, "--split", "holdout")
    assert p.returncode == 0, p.stderr
    a = read(tmp_path / "audit.jsonl")
    assert len(a) == 30 and len({r["id"] for r in a}) == 30
    assert all(num(r) < DEV_BASE for r in a)
    assert sum(num(r) < 100 for r in a) == 15


def test_dev_only(tmp_path):
    rows = rows_for("dev", DEV_BASE, 20, 20) + rows_for("holdout", 0, 20, 20)
    assert audit(tmp_path, rows, "--split", "dev").returncode == 0
    assert all(num(r) >= DEV_BASE for r in read(tmp_path / "audit.jsonl"))


def test_no_split_rows_excluded(tmp_path):
    # the null-split rows are the only way to reach 15 supported
    rows = rows_for("holdout", 0, 10, 20) + rows_for(None, DEV_BASE, 10, 0)
    p = audit(tmp_path, rows, "--split", "holdout")
    assert p.returncode != 0
    assert "holdout split" in p.stderr


def test_partly_counts_as_not_supported_in_split(tmp_path):
    rows = rows_for("holdout", 0, 15, 15, part=8) + rows_for("dev", DEV_BASE, 20, 20)
    p = audit(tmp_path, rows, "--split", "holdout")
    assert p.returncode == 0, p.stderr
    assert len(read(tmp_path / "audit.jsonl")) == 30


def test_human_labelled_and_unlabelled_rows_stay_out(tmp_path):
    rows = rows_for("holdout", 0, 16, 15)
    rows[0]["human_label"] = SUP  # human-labelled: out
    rows[1]["model_label"] = None  # no model label: out, leaving 14 supported
    assert audit(tmp_path, rows, "--split", "holdout").returncode != 0


def test_deterministic_with_split(tmp_path):
    rows = rows_for("holdout", 0, 25, 25) + rows_for("dev", DEV_BASE, 20, 20)
    assert audit(tmp_path, rows, "--split", "holdout").returncode == 0
    first = (tmp_path / "audit.jsonl").read_text()
    (tmp_path / "audit.jsonl").unlink()
    again = cli(
        tmp_path, "labels", "audit", "set.jsonl", "--out", "audit.jsonl", "--split", "holdout"
    )
    assert again.returncode == 0
    assert (tmp_path / "audit.jsonl").read_text() == first


def test_without_split_unchanged_by_split_values(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    split_rows = rows_for("dev", DEV_BASE, 10, 10) + rows_for("holdout", 0, 10, 10)
    plain = [{**r, "split": None} for r in split_rows]
    assert audit(a, split_rows).returncode == 0
    assert audit(b, plain).returncode == 0
    assert read(a / "audit.jsonl") == read(b / "audit.jsonl")
    assert len(read(a / "audit.jsonl")) == 30


def test_short_class_message_with_split(tmp_path):
    rows = rows_for("holdout", 0, 10, 20) + rows_for("dev", DEV_BASE, 30, 30)
    p = audit(tmp_path, rows, "--split", "holdout")
    assert p.returncode != 0
    assert "15" in p.stderr and SUP in p.stderr and "the holdout split has 10" in p.stderr
    assert not (tmp_path / "audit.jsonl").exists() or not read(tmp_path / "audit.jsonl")


def test_short_class_message_without_split(tmp_path):
    p = audit(tmp_path, rows_for(None, 0, 10, 20))
    assert p.returncode != 0
    assert "the set has 10" in p.stderr


def test_invalid_split_rejected(tmp_path):
    p = audit(tmp_path, rows_for("holdout", 0, 20, 20), "--split", "test")
    assert p.returncode != 0
    assert not (tmp_path / "audit.jsonl").exists()
