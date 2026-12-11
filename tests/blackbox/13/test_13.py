"""Slice 13: critic eval and recall eval. CLI only, offline (replay), results in tmp cwd.

Spec leaves the results-file layout beyond the per-model entry loose, and the replay value shape
for eval calls is internal; the helpers below are tolerant of both (reply shape copied from 10).
"""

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
SUP, PART, UNS = "supported", "partly_supported", "unsupported"
BLOCK = (
    "import socket\n"
    "def _no(*a, **k):\n    raise OSError('network blocked by test')\n"
    "socket.socket.connect = _no\nsocket.socket.connect_ex = _no\n"
)


def cli(cwd, *args):
    sc = Path(cwd) / "sc"
    sc.mkdir(exist_ok=True)
    (sc / "sitecustomize.py").write_text(BLOCK)
    env = {**os.environ, "RESEARCH_AGENT_DB": str(Path(cwd) / "s.sqlite"), "PYTHONPATH": str(sc)}
    return subprocess.run(
        ["uv", "run", "--project", str(ROOT), "research-agent", *args],
        cwd=cwd, env=env, capture_output=True, text=True, timeout=120,
    )  # fmt: skip


def reply(text, parsed):
    return {
        "text": text, "tool_calls": [], "parsed": parsed, "model": "fake",
        "input_tokens": 10, "output_tokens": 5, "est_cost_usd": None,
    }  # fmt: skip


def verdict(v, rid):
    # one marked Detail that repeats the Claim ("claim <rid>"), so its digits are covered
    parsed = {"details": [{"detail": f"claim {rid}", "stated": v == SUP}]}
    return reply(json.dumps(parsed), parsed)


BAD = reply("this is not json", None)

# 4 supported, 4 unsupported, 2 partly in holdout; 2 dev rows that must not count
ROWS = (
    [(f"w/2026-12-06/s{i}", SUP, "holdout") for i in range(4)]
    + [(f"w/2026-12-06/u{i}", UNS, "holdout") for i in range(4)]
    + [(f"w/2026-12-06/p{i}", PART, "holdout") for i in range(2)]
    + [("w/2026-12-06/ds", SUP, "dev"), ("w/2026-12-06/du", UNS, "dev")]
)


def mk(rid, label, split):
    return {
        "id": rid, "claim": f"claim {rid}", "evidence": f"ev {rid}", "model_label": label,
        "human_label": label, "label": label, "label_source": "human", "perturbed": False,
        "split": split,
    }  # fmt: skip


def setup(d, audit="pass"):
    d.mkdir(exist_ok=True)
    (d / "set.jsonl").write_text("\n".join(json.dumps(mk(*r)) for r in ROWS) + "\n")
    if audit == "pass":
        res = {"agreed": 30, "total": 30, "passed": True, "disagreements": []}
    elif audit == "fail":
        res = {"agreed": 20, "total": 30, "passed": False, "disagreements": ["a", "b"]}
    else:
        res = None
    if res:
        (d / "audit_result.json").write_text(json.dumps(res))


def recordings(d, model_fn, models, skip=()):
    rdir = d / "rec"
    rdir.mkdir(exist_ok=True)
    llm = {}
    for m in models:
        for rid, label, _ in ROWS:
            llm[f"eval|{m}|{rid}"] = model_fn(m, rid, label)
    for k in skip:
        llm.pop(k)
    (rdir / "llm.json").write_text(json.dumps(llm))
    (rdir / "web.json").write_text("{}")
    return rdir


def run_eval(d, models, fn, split="holdout", skip=(), audit="pass"):
    setup(d, audit)
    rdir = recordings(d, fn, models, skip)
    return cli(d, "eval", "critic", "--set", "set.jsonl", "--split", split,
               "--models", ",".join(models), "--replay", str(rdir))  # fmt: skip


def result(d, prefix="critic-holdout"):
    fs = list((d / "evals" / "results").glob(f"{prefix}-*.json"))
    assert len(fs) == 1, fs
    return fs[0], json.loads(fs[0].read_text())


def entry(res, model):
    """Find the per-model entry: a dict under key == model, or a dict naming the model."""

    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get(model), dict) and "false_reject" in o[model]:
                yield o[model]
            if "false_reject" in o and model in o.values():
                yield o
            for v in o.values():
                yield from walk(v)
        elif isinstance(o, list):
            for v in o:
                yield from walk(v)

    found = list(walk(res))
    assert found, f"no entry for {model} in {res}"
    return found[0]


def keys(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from keys(v)
    elif isinstance(o, list):
        for v in o:
            yield from keys(v)


def always(v):
    return lambda m, rid, label: verdict(v, rid)


def test_rates_as_k_n_rate_per_model(tmp_path):
    def fn(m, rid, label):
        return verdict(SUP, rid) if m == "alpha" else verdict(UNS, rid)

    p = run_eval(tmp_path, ["alpha", "beta"], fn)
    assert p.returncode == 0, p.stderr
    _, res = result(tmp_path)
    a, b = entry(res, "alpha"), entry(res, "beta")
    # holdout only: 6 not-supported (partly counts), 4 supported
    assert a["false_accept"] == {"k": 6, "n": 6, "rate": 1.0}
    assert a["false_reject"] == {"k": 0, "n": 4, "rate": 0.0}
    assert b["false_accept"] == {"k": 0, "n": 6, "rate": 0.0}
    assert b["false_reject"] == {"k": 4, "n": 4, "rate": 1.0}
    assert a["parse_failures"] == 0 and b["parse_failures"] == 0


def test_dev_split_uses_dev_rows(tmp_path):
    p = run_eval(tmp_path, ["alpha"], always(SUP), split="dev")
    assert p.returncode == 0, p.stderr
    _, res = result(tmp_path, "critic-dev")
    e = entry(res, "alpha")
    assert e["false_accept"] == {"k": 1, "n": 1, "rate": 1.0}
    assert e["false_reject"]["n"] == 1


def test_fractional_rate(tmp_path):
    def fn(m, rid, label):
        return verdict(SUP, rid) if rid.split("/")[-1] in ("u0", "u1", "p0") else verdict(UNS, rid)

    assert run_eval(tmp_path, ["alpha"], fn).returncode == 0
    e = entry(result(tmp_path)[1], "alpha")
    assert e["false_accept"]["k"] == 3 and e["false_accept"]["n"] == 6
    assert abs(e["false_accept"]["rate"] - 0.5) < 1e-9


def test_parse_failure_counts_wrong_in_both(tmp_path):
    def fn(m, rid, label):
        if m == "allbad":
            return BAD
        if rid.endswith("/u0") or rid.endswith("/s0"):
            return BAD
        return verdict(SUP if label == SUP else UNS, rid)

    p = run_eval(tmp_path, ["allbad", "mixed"], fn)
    assert p.returncode == 0, p.stderr
    res = result(tmp_path)[1]
    a, m = entry(res, "allbad"), entry(res, "mixed")
    assert a["false_accept"]["k"] == 6 and a["false_reject"]["k"] == 4
    assert a["parse_failures"] == 10
    assert m["false_accept"]["k"] == 1 and m["false_accept"]["n"] == 6
    assert abs(m["false_accept"]["rate"] - 1 / 6) < 1e-9
    assert m["false_reject"]["k"] == 1 and m["false_reject"]["n"] == 4
    assert m["false_reject"]["rate"] == 0.25
    assert m["parse_failures"] == 2


def test_false_accept_listed_before_false_reject(tmp_path):
    assert run_eval(tmp_path, ["alpha"], always(SUP)).returncode == 0
    txt = result(tmp_path)[0].read_text()
    assert txt.index("false_accept") < txt.index("false_reject")


def test_claude_critic_flag(tmp_path):
    p = run_eval(tmp_path, ["claude-test-model", "alpha"], always(SUP))
    assert p.returncode == 0, p.stderr
    res = result(tmp_path)[1]
    assert entry(res, "claude-test-model")["claude_critic"] is True
    assert entry(res, "alpha")["claude_critic"] is False


def test_results_file_metadata(tmp_path):
    assert run_eval(tmp_path, ["alpha", "beta"], always(SUP)).returncode == 0
    path, res = result(tmp_path)
    assert path.parent == tmp_path / "evals" / "results"
    ks = [k.lower() for k in keys(res)]
    for needle in ("git", "prompt", "seed"):
        assert any(needle in k for k in ks), (needle, ks)
    txt = path.read_text()
    for needle in ("alpha", "beta", "holdout"):
        assert needle in txt


def test_headline_present_when_audit_passed(tmp_path):
    assert run_eval(tmp_path, ["alpha"], always(SUP)).returncode == 0
    res = result(tmp_path)[1]
    assert "headline" in res and res["headline"] is not None


def test_audit_missing_headline_null_exit_0(tmp_path):
    p = run_eval(tmp_path, ["alpha"], always(SUP), audit="none")
    assert p.returncode == 0, p.stderr
    res = result(tmp_path)[1]
    assert "headline" in res and res["headline"] is None
    assert any("reason" in k.lower() for k in keys(res))


def test_audit_failed_headline_null_exit_0(tmp_path):
    p = run_eval(tmp_path, ["alpha"], always(SUP), audit="fail")
    assert p.returncode == 0, p.stderr
    res = result(tmp_path)[1]
    assert "headline" in res and res["headline"] is None
    assert any("reason" in k.lower() for k in keys(res))


def test_replay_missing_key_stops_with_key_named(tmp_path):
    miss = "eval|beta|w/2026-12-06/u1"
    p = run_eval(tmp_path, ["alpha", "beta"], always(SUP), skip=[miss])
    assert p.returncode == 1
    assert miss in p.stdout + p.stderr
    out = tmp_path / "evals" / "results"
    assert not out.exists() or not list(out.glob("*.json"))


def test_replay_models_use_own_recordings(tmp_path):
    def fn(m, rid, label):
        return verdict(SUP, rid) if m == "alpha" else verdict(UNS, rid)

    assert run_eval(tmp_path, ["beta", "alpha"], fn).returncode == 0
    res = result(tmp_path)[1]
    assert entry(res, "alpha")["false_accept"]["k"] == 6
    assert entry(res, "beta")["false_accept"]["k"] == 0


def test_record_and_replay_together_rejected(tmp_path):
    setup(tmp_path)
    p = cli(tmp_path, "eval", "critic", "--set", "set.jsonl", "--split", "holdout",
            "--models", "alpha", "--record", "r1", "--replay", "r2")  # fmt: skip
    assert p.returncode != 0


def test_make_eval_target():
    p = subprocess.run(["make", "-n", "eval"], cwd=ROOT, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    out = p.stdout
    assert "eval critic" in out and "--set evals/labelled.jsonl" in out
    assert "--split holdout" in out and "--models" in out


# ---- recall
def stored_runs(tmp_path):
    tags = ("v1", "v2", "v3", "v4")
    w = Watch(name="w1", topic="t", seeds=["o/a"], budget=B)
    web = Web({"o/a": [rel("o/a", t) for t in tags]})
    run_watch(w, llm=LLM([submit(*[claim(t) for t in tags])]), web=web,
              reports_dir=tmp_path / "r", db_path=tmp_path / "s.sqlite",
              end_date=date(2026, 12, 6))  # fmt: skip
    web2 = Web({"o/a": [rel("o/a", t) for t in tags]})
    run_watch(w, llm=LLM([submit(claim("v1"))]), web=web2,
              reports_dir=tmp_path / "r", db_path=tmp_path / "s.sqlite",
              end_date=date(2026, 12, 13))  # fmt: skip


def test_recall_collects_every_stored_run(tmp_path):
    stored_runs(tmp_path)
    p = cli(tmp_path, "eval", "recall", "--watch", "w1")
    assert p.returncode == 0, p.stderr
    path, res = result(tmp_path, "recall-w1")
    assert path.parent == tmp_path / "evals" / "results"
    txt = path.read_text()
    assert "2026-12-06" in txt and "2026-12-13" in txt
