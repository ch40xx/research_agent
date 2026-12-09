"""Slice 12: labelled-set export, split, audit, agree. CLI only; store made offline via run_watch."""

import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "06"))
from test_06 import LLM, Web, claim, rel, submit  # noqa: E402

from research_agent.run import run_watch  # noqa: E402
from research_agent.watch import Watch  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
B = {"discovery_searches": 0, "discovery_fetches": 0}
# label vocabulary is unpinned in the spec (spec-gap); mirrors the Verdict names
SUP, PART, UNS = "supported", "partly_supported", "unsupported"


def cli(cwd, *args):
    env = {**os.environ, "RESEARCH_AGENT_DB": str(Path(cwd) / "s.sqlite")}
    return subprocess.run(
        ["uv", "run", "--project", str(ROOT), "research-agent", *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


def store(tmp_path, tags=("v1", "v2", "v3", "v4")):
    web = Web({"o/a": [rel("o/a", t) for t in tags]})
    llm = LLM([submit(*[claim(t) for t in tags])])
    w = Watch(name="w1", topic="t", seeds=["o/a"], budget=B)
    run_watch(
        w,
        llm=llm,
        web=web,
        reports_dir=tmp_path / "r",
        db_path=tmp_path / "s.sqlite",
        end_date=date(2026, 12, 6),
    )


def read(p):
    return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]


def write(p, rows):
    Path(p).write_text("\n".join(json.dumps(r) for r in rows) + "\n")


def mk(i, label, **kw):
    r = {
        "id": f"w/2026-12-06/c{i}",
        "claim": f"claim {i}",
        "evidence": f"ev {i}",
        "model_label": label,
        "human_label": None,
        "label": label,
        "label_source": "model",
        "perturbed": False,
        "split": None,
    }
    r.update(kw)
    return r


def num(row_id):
    return int(row_id.split("/")[-1][1:])


def cls(rows, sup):
    return [r for r in rows if (r["label"] == SUP) == sup]


# ---- export
def test_export_rows(tmp_path):
    store(tmp_path)
    p = cli(tmp_path, "export", "--watch", "w1", "--out", "out.jsonl")
    assert p.returncode == 0, p.stderr
    rows = read(tmp_path / "out.jsonl")
    assert len(rows) == 4
    for r in rows:
        assert r["id"].startswith("w1/2026-12-06/o/a-")
        assert r["claim"].startswith("claim-v") and r["evidence"]
        assert r["model_label"] is None and r["human_label"] is None
        assert r["split"] is None and not r["perturbed"]
    assert len({r["id"] for r in rows}) == 4


def test_export_n_and_deterministic(tmp_path):
    store(tmp_path)
    assert cli(tmp_path, "export", "--watch", "w1", "--out", "a.jsonl", "--n", "2").returncode == 0
    assert cli(tmp_path, "export", "--watch", "w1", "--out", "b.jsonl", "--n", "2").returncode == 0
    a, b = read(tmp_path / "a.jsonl"), read(tmp_path / "b.jsonl")
    assert len(a) == 2 and a == b


def test_export_uses_version_1_draft(tmp_path):
    web = Web({"o/a": [rel("o/a", "v1")]})

    def rev(n):
        return submit(claim()) if n == 1 else submit({**claim(), "id": "o/a-1", "text": "REVISED"})

    llm = LLM(rev, critic=lambda k: "unsupported" if k == 1 else "supported")
    w = Watch(name="w1", topic="t", seeds=["o/a"], budget=B)
    run_watch(
        w,
        llm=llm,
        web=web,
        reports_dir=tmp_path / "r",
        db_path=tmp_path / "s.sqlite",
        end_date=date(2026, 12, 6),
    )
    assert cli(tmp_path, "export", "--watch", "w1", "--out", "o.jsonl").returncode == 0
    assert [r["claim"] for r in read(tmp_path / "o.jsonl")] == ["claim-v1"]


def test_export_unknown_watch_nonzero(tmp_path):
    store(tmp_path)
    assert cli(tmp_path, "export", "--watch", "nope", "--out", "o.jsonl").returncode != 0


# ---- split
def split_set(d, ns=11, nu=19):
    write(d / "set.jsonl", [mk(i, SUP) for i in range(ns)] + [mk(100 + i, UNS) for i in range(nu)])


def test_split_rounding_per_label(tmp_path):
    split_set(tmp_path)
    assert cli(tmp_path, "labels", "split", "set.jsonl").returncode == 0
    rows = read(tmp_path / "set.jsonl")
    for sup, n in ((True, 11), (False, 19)):
        c = cls(rows, sup)
        assert len(c) == n
        assert sum(r["split"] == "dev" for r in c) == n // 3
        assert sum(r["split"] == "holdout" for r in c) == n - n // 3


def test_split_idempotent(tmp_path):
    split_set(tmp_path)
    cli(tmp_path, "labels", "split", "set.jsonl")
    first = (tmp_path / "set.jsonl").read_text()
    assert cli(tmp_path, "labels", "split", "set.jsonl").returncode == 0
    assert (tmp_path / "set.jsonl").read_text() == first


def test_split_existing_never_change_new_rows_get_one(tmp_path):
    split_set(tmp_path)
    cli(tmp_path, "labels", "split", "set.jsonl")
    before = {r["id"]: r["split"] for r in read(tmp_path / "set.jsonl")}
    write(
        tmp_path / "set.jsonl", read(tmp_path / "set.jsonl") + [mk(200 + i, UNS) for i in range(6)]
    )
    assert cli(tmp_path, "labels", "split", "set.jsonl").returncode == 0
    after = read(tmp_path / "set.jsonl")
    assert len(after) == 36
    for r in after:
        if r["id"] in before:
            assert r["split"] == before[r["id"]]
        else:
            assert r["split"] in ("dev", "holdout")


def test_split_deterministic(tmp_path):
    (tmp_path / "x").mkdir()
    split_set(tmp_path)
    split_set(tmp_path / "x")
    cli(tmp_path, "labels", "split", "set.jsonl")
    cli(tmp_path / "x", "labels", "split", "set.jsonl")
    assert read(tmp_path / "set.jsonl") == read(tmp_path / "x" / "set.jsonl")


# ---- audit
def full_set(d):
    write(d / "set.jsonl", [mk(i, SUP) for i in range(20)] + [mk(100 + i, UNS) for i in range(20)])


def test_audit_picks_15_each_and_hides_labels(tmp_path):
    full_set(tmp_path)
    p = cli(tmp_path, "labels", "audit", "set.jsonl", "--out", "audit.jsonl")
    assert p.returncode == 0, p.stderr
    a = read(tmp_path / "audit.jsonl")
    assert len(a) == 30 and len({r["id"] for r in a}) == 30
    for r in a:
        assert set(r) == {"id", "claim", "evidence", "human_label"}
        assert r["human_label"] in (None, "")
    assert sum(num(r["id"]) < 100 for r in a) == 15


def test_audit_deterministic(tmp_path):
    full_set(tmp_path)
    cli(tmp_path, "labels", "audit", "set.jsonl", "--out", "a1.jsonl")
    cli(tmp_path, "labels", "audit", "set.jsonl", "--out", "a2.jsonl")
    assert read(tmp_path / "a1.jsonl") == read(tmp_path / "a2.jsonl")


def test_audit_partly_counts_as_not_supported_for_class(tmp_path):
    rows = (
        [mk(i, SUP) for i in range(15)]
        + [mk(100 + i, PART) for i in range(8)]
        + [mk(200 + i, UNS) for i in range(7)]
    )
    write(tmp_path / "set.jsonl", rows)
    p = cli(tmp_path, "labels", "audit", "set.jsonl", "--out", "audit.jsonl")
    assert p.returncode == 0, p.stderr
    assert len(read(tmp_path / "audit.jsonl")) == 30


def test_audit_refuses_small_class(tmp_path):
    for small, (ns, nu) in (("sup", (14, 20)), ("uns", (20, 14))):
        d = tmp_path / small
        d.mkdir()
        write(
            d / "set.jsonl", [mk(i, SUP) for i in range(ns)] + [mk(100 + i, UNS) for i in range(nu)]
        )
        p = cli(d, "labels", "audit", "set.jsonl", "--out", "audit.jsonl")
        assert p.returncode != 0
        assert "15" in p.stderr + p.stdout or "14" in p.stderr + p.stdout
        assert not (d / "audit.jsonl").exists() or not read(d / "audit.jsonl")


# ---- agree
def audited(d, flips=0, human_not=UNS):
    full_set(d)
    # 15+15 picked from 20+20
    assert cli(d, "labels", "audit", "set.jsonl", "--out", "audit.jsonl").returncode == 0
    a = read(d / "audit.jsonl")
    for k, r in enumerate(a):
        model_sup = num(r["id"]) < 100
        agree = k >= flips
        if agree:
            r["human_label"] = SUP if model_sup else human_not
        else:
            r["human_label"] = human_not if model_sup else SUP
    write(d / "audit.jsonl", a)
    return a


def result(d):
    return json.loads((d / "audit_result.json").read_text())


def test_agree_pass_28(tmp_path):
    audited(tmp_path, flips=2)
    p = cli(tmp_path, "labels", "agree", "set.jsonl", "audit.jsonl")
    assert p.returncode == 0, p.stderr
    r = result(tmp_path)
    assert (r["agreed"], r["total"], r["passed"]) == (28, 30, True)
    assert len(r["disagreements"]) == 2


def test_agree_boundary_27_passes_26_fails(tmp_path):
    audited(tmp_path, flips=3)
    cli(tmp_path, "labels", "agree", "set.jsonl", "audit.jsonl")
    assert (result(tmp_path)["agreed"], result(tmp_path)["passed"]) == (27, True)
    d = tmp_path / "f"
    d.mkdir()
    audited(d, flips=4)
    cli(d, "labels", "agree", "set.jsonl", "audit.jsonl")
    assert (result(d)["agreed"], result(d)["passed"]) == (26, False)
    assert len(result(d)["disagreements"]) == 4


def test_agree_partly_human_counts_as_not_supported(tmp_path):
    audited(tmp_path, flips=0, human_not=PART)
    assert cli(tmp_path, "labels", "agree", "set.jsonl", "audit.jsonl").returncode == 0
    r = result(tmp_path)
    assert (r["agreed"], r["total"], r["passed"]) == (30, 30, True)


def test_agree_copies_human_labels_into_set(tmp_path):
    a = audited(tmp_path, flips=2)
    cli(tmp_path, "labels", "agree", "set.jsonl", "audit.jsonl")
    by = {r["id"]: r for r in read(tmp_path / "set.jsonl")}
    assert len(by) == 40
    for r in a:
        row = by[r["id"]]
        assert row["human_label"] == r["human_label"]
        assert row["label"] == r["human_label"]
        assert row["label_source"] == "human"
    ids = {r["id"] for r in a}
    assert all(r["label_source"] != "human" for i, r in by.items() if i not in ids)
