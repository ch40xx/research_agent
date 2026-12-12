import json
from pathlib import Path

import pytest
from fakes import FakeLLM, reply
from test_graph import ruling

from research_agent import evals, labels
from research_agent.cli import main
from research_agent.guard import missing_numbers
from research_agent.store import connect

FIXTURE = Path(__file__).parent / "fixtures" / "labelled.jsonl"
EVAL_TAPE = Path(__file__).parent / "fixtures" / "replay" / "eval"


def test_score_counts_parse_failures_wrong_in_both_rates():
    s = evals.score(
        [
            ("unsupported", evals.PARSE_FAILURE),  # false accept
            ("supported", evals.PARSE_FAILURE),  # false reject
            ("unsupported", "unsupported"),
            ("supported", "supported"),
        ]
    )
    assert s["false_accept"] == {"k": 1, "n": 2, "rate": 0.5}
    assert s["false_reject"] == {"k": 1, "n": 2, "rate": 0.5}
    assert s["parse_failures"] == 2


def test_score_partly_supported_is_not_supported_on_both_sides():
    s = evals.score(
        [
            ("partly_supported", "supported"),  # false accept: the label is not supported
            ("partly_supported", "partly_supported"),
            ("supported", "partly_supported"),  # false reject
            ("unsupported", "supported"),
        ]
    )
    assert s["false_accept"] == {"k": 2, "n": 3, "rate": 2 / 3}
    assert s["false_reject"] == {"k": 1, "n": 1, "rate": 1.0}


def test_score_empty_class_has_no_rate():
    assert evals.score([("supported", "supported")])["false_accept"] == {
        "k": 0,
        "n": 0,
        "rate": None,
    }


# evidence defaults to the claim's own digits so the number pre-check passes the row
def write_set(tmp_path, rows, evidence=None):
    evidence = evidence or {}
    path = tmp_path / "set.jsonl"
    labels.write_rows(
        path,
        [
            labels.Row(
                id=i,
                claim=f"claim {i}",
                evidence=evidence.get(i, f"ev {i}"),
                human_label=label,
                split=split,
            )
            for i, label, split in rows
        ],
    )
    return path


ROWS = [
    ("r1", "supported", "holdout"),
    ("r2", "unsupported", "holdout"),
    ("r3", "partly_supported", "holdout"),
    ("r4", "supported", "dev"),
]


def script(model, verdicts):
    return {(rid, model, 1): ruling(v) for rid, v in verdicts.items()}


def run(tmp_path, llm, models=("m1",), evidence=None, **kw):
    path = evals.run_critic_eval(
        write_set(tmp_path, ROWS, evidence), "holdout", list(models), llm, tmp_path / "res", **kw
    )
    return json.loads(path.read_text())


def test_critic_eval_scores_only_the_split_and_has_no_headline_without_audit(tmp_path):
    llm = FakeLLM(script("m1", {"r1": "supported", "r2": "supported", "r3": "unsupported"}))
    doc = run(tmp_path, llm)
    assert doc["results"]["m1"]["false_accept"] == {"k": 1, "n": 2, "rate": 0.5}
    assert doc["results"]["m1"]["false_reject"] == {"k": 0, "n": 1, "rate": 0.0}
    assert doc["sizes"] == {"rows": 3, "supported": 1, "not_supported": 2}
    assert doc["label_sources"] == {"human": 3}
    assert doc["headline"] is None and "audit_result.json" in doc["reason"]
    assert doc["seed"] == 0 and len(doc["prompt_sha256"]) == 64
    assert [c["key"][0] for c in llm.calls] == ["r1", "r2", "r3"]


def test_row_failing_the_pre_check_scores_unsupported_without_a_model_call(tmp_path):
    # r1 is labelled supported but its Claim's number is not in its Evidence; r2 is a not-supported
    # row the Critic would have accepted
    llm = FakeLLM(script("m1", {"r2": "supported", "r3": "unsupported"}))
    doc = run(tmp_path, llm, evidence={"r1": "nothing"}, checkpoint=tmp_path / "cp.jsonl")
    assert [c["key"][0] for c in llm.calls] == ["r2", "r3"]
    assert doc["pre_check"] == {"rejected": 1, "rejected_supported": 1}
    assert doc["results"]["m1"]["false_reject"] == {"k": 1, "n": 1, "rate": 1.0}
    assert doc["results"]["m1"]["false_accept"] == {"k": 1, "n": 2, "rate": 0.5}


def test_release_version_counts_only_for_a_row_from_release_notes(tmp_path):
    path = write_set(tmp_path, ROWS, {r: "nothing" for r in ("r1", "r2", "r3", "r4")})
    rows = labels.read_rows(path)
    for r, notes in zip(rows, (True, False, True, False), strict=True):
        r.claim, r.release_tag, r.from_release_notes = "v1.8.2 shipped", "v1.8.2", notes
    rows[2].claim = "v1.9.0 shipped"  # another Release's version still fails
    labels.write_rows(path, rows)
    llm = FakeLLM(script("m1", {"r1": "supported"}))
    doc = json.loads(
        evals.run_critic_eval(path, "holdout", ["m1"], llm, tmp_path / "res").read_text()
    )
    assert [c["key"][0] for c in llm.calls] == ["r1"]
    assert doc["pre_check"] == {"rejected": 2, "rejected_supported": 0}


def test_row_without_the_release_fields_still_reads_and_gets_no_allowance(tmp_path):
    p = tmp_path / "old.jsonl"
    p.write_text('{"id": "x", "claim": "c", "evidence": "e"}\n')
    (r,) = labels.read_rows(p)
    assert (r.release_tag, r.from_release_notes) == (None, False)


def test_pre_check_rejecting_a_not_supported_row_is_a_correct_reject(tmp_path):
    llm = FakeLLM(script("m1", {"r1": "supported", "r3": "unsupported"}))
    doc = run(tmp_path, llm, evidence={"r2": "nothing"})
    assert doc["pre_check"] == {"rejected": 1, "rejected_supported": 0}
    assert doc["results"]["m1"]["false_accept"]["k"] == 0
    assert "r2" not in [c["key"][0] for c in llm.calls]


def test_pre_check_counts_are_zero_when_nothing_fails(tmp_path):
    llm = FakeLLM(script("m1", {"r1": "supported", "r2": "unsupported", "r3": "unsupported"}))
    assert run(tmp_path, llm)["pre_check"] == {"rejected": 0, "rejected_supported": 0}


def test_unparseable_reply_is_a_parse_failure(tmp_path):
    llm = FakeLLM(
        {
            ("r1", "m1", 1): reply("not json"),
            ("r2", "m1", 1): ruling("unsupported"),
            ("r3", "m1", 1): ruling("unsupported"),
        }
    )
    r = run(tmp_path, llm)["results"]["m1"]
    assert r["parse_failures"] == 1
    assert r["false_reject"]["k"] == 1 and r["false_accept"]["k"] == 0


@pytest.mark.parametrize(
    ("audit", "reason"),
    [
        ({"agreed": 28, "total": 30, "passed": True, "disagreements": []}, None),
        ({"agreed": 20, "total": 30, "passed": False, "disagreements": []}, "20 of 30"),
    ],
)
def test_headline_needs_a_passed_audit(tmp_path, audit, reason):
    (tmp_path / labels.AUDIT_RESULT).write_text(json.dumps(audit))
    llm = FakeLLM(script("m1", {"r1": "supported", "r2": "unsupported", "r3": "unsupported"}))
    doc = run(tmp_path, llm)
    if reason is None:
        assert doc["headline"] == {"m1": {"false_accept": {"k": 0, "n": 2, "rate": 0.0}}}
        assert doc["reason"] is None
    else:
        assert doc["headline"] is None and reason in doc["reason"]


def test_claude_critic_flag_and_per_model_calls(tmp_path):
    llm = FakeLLM(
        {
            **script("claude-x", {"r1": "supported", "r2": "supported", "r3": "supported"}),
            **script("qwen", {"r1": "unsupported", "r2": "unsupported", "r3": "unsupported"}),
        }
    )
    r = run(tmp_path, llm, models=("claude-x", "qwen"))["results"]
    assert (r["claude-x"]["claude_critic"], r["qwen"]["claude_critic"]) == (True, False)
    assert r["claude-x"]["false_accept"]["k"] == 2 and r["qwen"]["false_accept"]["k"] == 0


def test_stopped_run_resumes_from_checkpoint_and_clears_it(tmp_path):
    cp = tmp_path / "res" / "cp.jsonl"
    first = FakeLLM({("r1", "m1", 1): ruling("supported"), ("r2", "m1", 1): ConnectionError("cap")})
    with pytest.raises(ConnectionError):
        run(tmp_path, first, checkpoint=cp)
    second = FakeLLM(
        {("r2", "m1", 1): ruling("unsupported"), ("r3", "m1", 1): ruling("unsupported")}
    )
    doc = run(tmp_path, second, checkpoint=cp)
    assert [c["key"][0] for c in second.calls] == ["r2", "r3"]
    assert doc["results"]["m1"]["false_accept"]["k"] == 0
    assert not list((tmp_path / "res").glob("cp*.jsonl"))


def test_checkpoint_from_another_prompt_is_not_reused(tmp_path):
    rows = ["r1"]
    cp = tmp_path / "cp.jsonl"
    cp.write_text(json.dumps({"key": "r1", "stamp": "old", "outcome": "supported"}) + "\n")
    out = evals.run_rows(rows, lambda k: {"outcome": "unsupported"}, cp, "new", "t")
    assert out[0]["outcome"] == "unsupported"


def test_set_without_labels_or_split_is_refused(tmp_path):
    path = write_set(tmp_path, [("r1", None, "holdout")])
    with pytest.raises(evals.EvalError, match="no label"):
        evals.run_critic_eval(path, "holdout", ["m1"], FakeLLM({}), tmp_path / "res")
    with pytest.raises(evals.EvalError, match="no rows in split"):
        evals.run_critic_eval(path, "dev", ["m1"], FakeLLM({}), tmp_path / "res")


def test_recall_pools_coverage_over_stored_runs(tmp_path):
    db = tmp_path / "s.sqlite"
    conn = connect(db)
    for d, cov in (
        ("2026-01-04", {"covered": 1, "total": 2}),
        ("2026-01-11", {"covered": 3, "total": 3}),
    ):
        conn.execute(
            "INSERT INTO runs (watch, end_date, models, usage, coverage, report_md) "
            "VALUES ('w', ?, '{}', '[]', ?, '')",
            (d, json.dumps(cov)),
        )
    conn.execute(
        "INSERT INTO runs (watch, end_date, models, usage, coverage, report_md) "
        "VALUES ('other', '2026-01-04', '{}', '[]', '{\"covered\": 0, \"total\": 9}', '')"
    )
    conn.commit()
    doc = json.loads(evals.run_recall_eval(db, "w", tmp_path / "res").read_text())
    assert [r["end_date"] for r in doc["runs"]] == ["2026-01-04", "2026-01-11"]
    assert doc["pooled"] == {"k": 4, "n": 5, "rate": 0.8}
    with pytest.raises(evals.EvalError, match="nope"):
        evals.run_recall_eval(db, "nope", tmp_path / "res")


def test_cli_replay_scores_each_model_from_its_own_recordings(tmp_path, monkeypatch, capsys):
    tape = tmp_path / "tape"
    tape.mkdir()

    def item(v):
        return {
            "text": "",
            "tool_calls": [],
            "model": "m",
            "input_tokens": 0,
            "output_tokens": 0,
            "est_cost_usd": None,
            "parsed": {"verdict": v, "reason": "r"},
        }

    (tape / "llm.json").write_text(
        json.dumps(
            {
                **{f"eval|a|{i}": item("supported") for i in ("r1", "r2", "r3")},
                **{f"eval|b|{i}": item("unsupported") for i in ("r1", "r2", "r3")},
            }
        )
    )
    monkeypatch.chdir(tmp_path)
    s = write_set(tmp_path, ROWS)
    assert (
        main(
            [
                "eval",
                "critic",
                "--set",
                str(s),
                "--split",
                "holdout",
                "--models",
                "a,b",
                "--replay",
                str(tape),
            ]
        )
        == 0
    )
    doc = json.loads(Path(capsys.readouterr().out.strip()).read_text())
    assert doc["results"]["a"]["false_accept"]["k"] == 2
    assert (
        doc["results"]["b"]["false_accept"]["k"] == 0
        and doc["results"]["b"]["false_reject"]["k"] == 1
    )
    assert "model_digests" not in doc


def test_cli_replay_miss_exits_nonzero(tmp_path, monkeypatch, capsys):
    (tmp_path / "llm.json").write_text("{}")
    monkeypatch.chdir(tmp_path)
    s = write_set(tmp_path, ROWS)
    code = main(
        [
            "eval",
            "critic",
            "--set",
            str(s),
            "--split",
            "holdout",
            "--models",
            "a",
            "--replay",
            str(tmp_path),
        ]
    )
    assert code == 1 and "eval|a|r1" in capsys.readouterr().err


@pytest.mark.skipif(not (EVAL_TAPE / "llm.json").exists(), reason="run `make record-eval-fixture`")
def test_fixture_replay_results_come_from_each_models_own_tape(tmp_path, monkeypatch, capsys):
    tape = json.loads((EVAL_TAPE / "llm.json").read_text())
    models = sorted({k.split("|")[1] for k in tape})
    rows = [r for r in labels.read_rows(FIXTURE) if r.split == "holdout"]
    monkeypatch.chdir(tmp_path)
    args = [
        "eval",
        "critic",
        "--set",
        str(FIXTURE),
        "--split",
        "holdout",
        "--models",
        ",".join(models),
    ]
    assert main([*args, "--replay", str(EVAL_TAPE)]) == 0
    doc = json.loads(Path(capsys.readouterr().out.strip()).read_text())
    for m in models:
        outcomes = [
            (
                r.label,
                "unsupported"
                if missing_numbers(r.claim, r.evidence)
                else (tape[f"eval|{m}|{r.id}"]["parsed"] or {}).get("verdict", evals.PARSE_FAILURE),
            )
            for r in rows
        ]
        assert {
            k: doc["results"][m][k] for k in ("false_accept", "false_reject", "parse_failures")
        } == evals.score(outcomes)
