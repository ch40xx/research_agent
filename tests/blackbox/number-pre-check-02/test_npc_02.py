"""Slice 02: eval critic applies the number pre-check first. CLI + replay, offline.

A failing row has no recording: a model call for it would miss in replay and crash the run.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "13"))
from test_13 import PART, SUP, UNS, cli, entry, reply, verdict  # noqa: E402

M = "alpha"


def row(rid, label, claim, ev, split="holdout"):
    return {
        "id": rid, "claim": claim, "evidence": ev, "model_label": label, "human_label": label,
        "label": label, "label_source": "human", "perturbed": False, "split": split,
    }  # fmt: skip


# (id, label, claim, evidence); "bad" rows state a number the evidence lacks
ROWS = [
    row("w/d/ok_s", SUP, "fixed in 1.8.3", "released v1.8.3 today"),
    row("w/d/ok_u", UNS, "no numbers here", "anything"),
    row("w/d/bad_s", SUP, "fixed in 1.9.0", "released v1.8.3 today"),
    row("w/d/bad_u", UNS, "adds 10 tools", "adds 3 tools"),
    row("w/d/bad_p", PART, "3 tools", "13 tools"),
    row("w/d/dev_bad", UNS, "version 2.0", "nothing", "dev"),
]


def run(d, rows, fn, split="holdout", models=(M,)):
    d.mkdir(exist_ok=True)
    (d / "set.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    (d / "audit_result.json").write_text(
        json.dumps({"agreed": 30, "total": 30, "passed": True, "disagreements": []})
    )
    llm = {}
    for m in models:
        for r in rows:
            if r["split"] == split and (v := fn(m, r)) is not None:
                llm[f"eval|{m}|{r['id']}"] = v
    rdir = d / "rec"
    rdir.mkdir(exist_ok=True)
    (rdir / "llm.json").write_text(json.dumps(llm))
    (rdir / "web.json").write_text("{}")
    p = cli(d, "eval", "critic", "--set", "set.jsonl", "--split", split,
            "--models", ",".join(models), "--replay", str(rdir))  # fmt: skip
    assert p.returncode == 0, p.stderr
    fs = list((d / "evals" / "results").glob(f"critic-{split}-*.json"))
    assert len(fs) == 1
    return json.loads(fs[0].read_text())


def no_call_for_bad(verdict_for_ok):
    return lambda m, r: None if "/bad_" in r["id"] else verdict(verdict_for_ok)


def test_failing_rows_need_no_model_call_and_count(tmp_path):
    res = run(tmp_path, ROWS, no_call_for_bad(SUP))
    assert res["pre_check"] == {"rejected": 3, "rejected_supported": 1}


def test_failing_row_scores_unsupported(tmp_path):
    # critic would say supported for passing rows; bad_s (labelled supported) is a false reject,
    # bad_u and bad_p are not false accepts; ok_u is the only false accept
    e = entry(run(tmp_path, ROWS, no_call_for_bad(SUP)), M)
    assert e["false_accept"] == {"k": 1, "n": 3, "rate": 1 / 3}
    assert e["false_reject"] == {"k": 1, "n": 2, "rate": 0.5}


def test_passing_rows_scored_from_critic(tmp_path):
    e = entry(run(tmp_path, ROWS, no_call_for_bad(UNS)), M)
    assert e["false_accept"]["k"] == 0 and e["false_accept"]["n"] == 3
    assert (
        e["false_reject"]["k"] == 2 and e["false_reject"]["n"] == 2
    )  # ok_s rejected by critic too


def test_zero_pre_check(tmp_path):
    rows = [r for r in ROWS if "/ok_" in r["id"]]
    res = run(tmp_path, rows, lambda m, r: verdict(SUP))
    assert res["pre_check"] == {"rejected": 0, "rejected_supported": 0}
    e = entry(res, M)
    assert e["false_accept"]["k"] == 1 and e["false_reject"]["k"] == 0


def test_pre_check_counts_only_chosen_split(tmp_path):
    res = run(tmp_path, ROWS, lambda m, r: None, split="dev")
    assert res["pre_check"] == {"rejected": 1, "rejected_supported": 0}
    assert entry(res, M)["false_accept"] == {"k": 0, "n": 1, "rate": 0.0}


def test_pre_check_same_for_every_model(tmp_path):
    res = run(tmp_path, ROWS, no_call_for_bad(SUP), models=("alpha", "beta"))
    assert res["pre_check"] == {"rejected": 3, "rejected_supported": 1}
    for m in ("alpha", "beta"):
        assert entry(res, m)["false_reject"]["k"] == 1


def test_parse_failure_on_passing_row_still_counted(tmp_path):
    bad = reply("not json", None)
    e = entry(
        run(
            tmp_path,
            ROWS,
            lambda m, r: None if "/bad_" in r["id"] else bad,
        ),
        M,
    )
    assert e["parse_failures"] == 2
