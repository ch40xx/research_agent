"""Slice 03 (critic-details): the eval scores marked-Detail replies through the Verdict rule.

Offline: replies are recorded in a temp dir and replayed with `eval critic --replay`.
"""

import inspect
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SUP, PART, UNS = "supported", "partly_supported", "unsupported"
OLD_RESULT = ROOT / "evals/results/critic-holdout-20261210T143358Z.json"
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


def reply(parsed, text=None):
    return {
        "text": text if text is not None else json.dumps(parsed), "tool_calls": [],
        "parsed": parsed, "model": "fake", "input_tokens": 10, "output_tokens": 5,
        "est_cost_usd": None,
    }  # fmt: skip


def marks(*pairs):
    return reply({"details": [{"detail": d, "stated": s} for d, s in pairs]})


# id suffix -> (claim text, label, scripted reply)
CASES = {
    "s_ok": ("adds retries in 1.8.2", SUP, marks(("adds retries in 1.8.2", True))),
    "s_uncovered": ("adds retries in 1.8.2", SUP, marks(("adds retries", True))),
    "s_one_unstated": (
        "adds retries in 1.8.2",
        SUP,
        marks(("adds retries", True), ("in 1.8.2", False)),
    ),
    "s_none": ("adds retries", SUP, reply({"details": []})),
    "u_none_stated": ("adds retries in 1.8.2", UNS, marks(("adds retries in 1.8.2", False))),
    "u_mixed": ("adds retries in 1.8.2", UNS, marks(("adds retries", True), ("in 1.8.2", False))),
    "u_all_stated": ("adds retries in 1.8.2", UNS, marks(("adds retries in 1.8.2", True))),
    "u_uncovered": ("adds retries in 1.8.2", UNS, marks(("adds retries", True))),
    "p_mixed": ("adds retries in 1.8.2", PART, marks(("adds retries", True), ("in 1.8.2", False))),
    "p_all_stated": ("adds retries in 1.8.2", PART, marks(("adds retries in 1.8.2", True))),
    "s_old_shape": ("adds retries", SUP, reply(None, text='{"verdict": 1}')),
    "s_blank": (
        "adds retries",
        SUP,
        reply(None, text='{"details": [{"detail": " ", "stated": true}]}'),
    ),
    "s_notjson": ("adds retries", SUP, reply(None, text="not json")),
}
ROWS = [(f"w/2026-12-06/{k}", c[1], c[0], c[2]) for k, c in CASES.items()]


def setup(d):
    d.mkdir(exist_ok=True)
    rows = [
        {"id": i, "claim": c, "evidence": "ev", "model_label": lab, "human_label": lab,
         "label": lab, "label_source": "human", "perturbed": False, "split": "holdout"}
        for i, lab, c, _ in ROWS
    ]  # fmt: skip
    (d / "set.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    (d / "audit_result.json").write_text(
        json.dumps({"agreed": 30, "total": 30, "passed": True, "disagreements": []})
    )
    rec = d / "rec"
    rec.mkdir(exist_ok=True)
    (rec / "llm.json").write_text(json.dumps({f"eval|m|{i}": r for i, _, _, r in ROWS}))
    (rec / "web.json").write_text("{}")
    return rec


def run(d):
    rec = setup(d)
    return cli(d, "eval", "critic", "--set", "set.jsonl", "--split", "holdout",
               "--models", "m", "--replay", str(rec))  # fmt: skip


def result(d):
    fs = list((d / "evals" / "results").glob("critic-holdout-*.json"))
    assert len(fs) == 1, fs
    return json.loads(fs[0].read_text())


def find(o, key):
    if isinstance(o, dict):
        if key in o:
            return o[key]
        for v in o.values():
            r = find(v, key)
            if r is not None:
                return r
    elif isinstance(o, list):
        for v in o:
            r = find(v, key)
            if r is not None:
                return r
    return None


def test_outcomes_come_from_the_verdict_rule(tmp_path):
    p = run(tmp_path)
    assert p.returncode == 0, p.stderr
    e = result(tmp_path)["results"]["m"]
    # not-supported rows: only outcome supported (u_all_stated, p_all_stated) is a false accept
    assert e["false_accept"]["n"] == 6
    assert e["false_accept"]["k"] == 2
    # supported rows: s_ok passes; s_uncovered, s_one_unstated, s_none are rejected by the rule;
    # s_old_shape, s_blank, s_notjson fail validation and count wrong
    assert e["false_reject"]["n"] == 7
    assert e["false_reject"]["k"] == 6
    assert e["parse_failures"] == 3


def test_parse_failures_are_wrong_in_both_rates(tmp_path):
    # non-validating reply: false accept on a not-supported row, false reject on a supported one
    parse_bad = reply(None, text="{}")
    d = tmp_path
    d.mkdir(exist_ok=True)
    global ROWS
    saved = ROWS
    ROWS = [
        ("w/2026-12-06/a", SUP, "adds x", parse_bad),
        ("w/2026-12-06/b", UNS, "adds x", parse_bad),
    ]
    try:
        assert run(d).returncode == 0
    finally:
        ROWS = saved
    e = result(d)["results"]["m"]
    assert e["false_accept"]["k"] == 1 and e["false_reject"]["k"] == 1
    assert e["parse_failures"] == 2


def test_prompt_hash_differs_from_baseline(tmp_path):
    assert run(tmp_path).returncode == 0
    new = find(result(tmp_path), "prompt_sha256")
    assert isinstance(new, str) and new
    old = find(json.loads(OLD_RESULT.read_text()), "prompt_sha256")
    assert new != old


def test_hash_is_stable_and_tracks_claims_and_guard_source(monkeypatch):
    from research_agent import claims, evals, guard

    base = evals.prompt_sha256()
    assert isinstance(base, str) and base == evals.prompt_sha256()
    real = inspect.getsource

    def patched(mod):
        src = real(mod)
        return src + "\n# changed\n" if mod is target else src

    for target in (claims, guard):
        monkeypatch.setattr(inspect, "getsource", patched)
        assert evals.prompt_sha256() != base, target.__name__
        monkeypatch.setattr(inspect, "getsource", real)
    assert evals.prompt_sha256() == base


def test_hash_tracks_prompt(monkeypatch):
    from research_agent import agents, evals

    base = evals.prompt_sha256()
    monkeypatch.setattr(agents, "CRITIC_SYSTEM", agents.CRITIC_SYSTEM + " extra")
    monkeypatch.setattr(evals, "CRITIC_SYSTEM", agents.CRITIC_SYSTEM, raising=False)
    assert evals.prompt_sha256() != base
