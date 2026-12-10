"""Slice 16: a repeat audit samples only rows with no human_label. CLI only, temp JSONL."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "12"))
from test_12 import SUP, UNS, cli, mk, num, read, result, write  # noqa: E402


def big(d, n=30):
    write(d / "set.jsonl", [mk(i, SUP) for i in range(n)] + [mk(100 + i, UNS) for i in range(n)])


def audit(d, out="audit.jsonl"):
    return cli(d, "labels", "audit", "set.jsonl", "--out", out)


def label_audit(d, name="audit.jsonl", flips=0):
    a = read(d / name)
    for k, r in enumerate(a):
        sup = num(r["id"]) < 100
        r["human_label"] = (SUP if sup else UNS) if k >= flips else (UNS if sup else SUP)
    write(d / name, a)
    return a


def test_rows_with_human_label_never_audited(tmp_path):
    rows = [mk(i, SUP) for i in range(30)] + [mk(100 + i, UNS) for i in range(30)]
    for r in rows[:10] + rows[30:40]:
        r.update(human_label=r["label"], label_source="human")
    write(tmp_path / "set.jsonl", rows)
    labelled = {r["id"] for r in rows if r["human_label"]}
    assert audit(tmp_path).returncode == 0
    a = read(tmp_path / "audit.jsonl")
    assert len(a) == 30 and not labelled & {r["id"] for r in a}
    assert sum(num(r["id"]) < 100 for r in a) == 15


def test_repeat_audit_after_agree_is_fresh_and_disjoint(tmp_path):
    big(tmp_path)
    assert audit(tmp_path).returncode == 0
    first = label_audit(tmp_path, flips=9)
    assert cli(tmp_path, "labels", "agree", "set.jsonl", "audit.jsonl").returncode == 0
    assert result(tmp_path)["passed"] is False
    p = audit(tmp_path, "audit2.jsonl")
    assert p.returncode == 0, p.stderr
    second = read(tmp_path / "audit2.jsonl")
    assert len(second) == 30 and sum(num(r["id"]) < 100 for r in second) == 15
    assert not {r["id"] for r in first} & {r["id"] for r in second}


def test_class_rule_applies_to_remaining_pool(tmp_path):
    big(tmp_path, n=20)
    assert audit(tmp_path).returncode == 0
    label_audit(tmp_path)
    cli(tmp_path, "labels", "agree", "set.jsonl", "audit.jsonl")
    # 20 per class minus 15 already human-labelled leaves 5: refuse
    p = audit(tmp_path, "audit2.jsonl")
    assert p.returncode != 0
    assert "15" in p.stderr + p.stdout
    assert not (tmp_path / "audit2.jsonl").exists() or not read(tmp_path / "audit2.jsonl")


def test_short_class_only_after_exclusion_refuses(tmp_path):
    rows = [mk(i, SUP) for i in range(20)] + [mk(100 + i, UNS) for i in range(20)]
    for r in rows[:6]:
        r.update(human_label=SUP, label_source="human")
    write(tmp_path / "set.jsonl", rows)
    p = audit(tmp_path)
    assert p.returncode != 0 and "15" in p.stderr + p.stdout


def test_deterministic_over_remaining_pool(tmp_path):
    big(tmp_path, n=40)
    audit(tmp_path)
    label_audit(tmp_path)
    cli(tmp_path, "labels", "agree", "set.jsonl", "audit.jsonl")
    audit(tmp_path, "b1.jsonl")
    audit(tmp_path, "b2.jsonl")
    assert read(tmp_path / "b1.jsonl") == read(tmp_path / "b2.jsonl")


def test_agree_scores_only_given_audit_file(tmp_path):
    big(tmp_path)
    audit(tmp_path)
    label_audit(tmp_path, flips=3)
    cli(tmp_path, "labels", "agree", "set.jsonl", "audit.jsonl")
    audit(tmp_path, "audit2.jsonl")
    a2 = label_audit(tmp_path, "audit2.jsonl", flips=1)
    assert cli(tmp_path, "labels", "agree", "set.jsonl", "audit2.jsonl").returncode == 0
    r = result(tmp_path)
    assert (r["agreed"], r["total"], r["passed"]) == (29, 30, True)
    assert r["disagreements"] == [a2[0]["id"]]
