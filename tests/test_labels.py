import json

import pytest
from test_store import END, go

from research_agent import labels
from research_agent.cli import main
from research_agent.labels import LabelError, Row


def rows_of(**counts):
    """counts: {model_label: how many}; ids sort in creation order."""
    out = []
    for lab, n in counts.items():
        out += [Row(id=f"{lab}-{i:02}", claim="c", evidence="e", model_label=lab) for i in range(n)]
    return out


def test_split_gives_one_third_rounded_down_per_label_to_dev():
    rows = rows_of(supported=10, unsupported=8)
    labels.assign_splits(rows)
    dev = lambda lab: sum(r.split == "dev" for r in rows if r.label == lab)  # noqa: E731
    assert (dev("supported"), dev("unsupported")) == (3, 2)
    assert all(r.split for r in rows)


def test_a_label_with_fewer_than_three_rows_has_no_dev_row():
    rows = rows_of(partly_supported=2)
    labels.assign_splits(rows)
    assert {r.split for r in rows} == {"holdout"}


def test_split_never_moves_an_assigned_row_and_is_repeatable():
    rows = rows_of(supported=9)
    labels.assign_splits(rows)
    first = {r.id: r.split for r in rows}
    labels.assign_splits(rows)
    assert {r.id: r.split for r in rows} == first
    more = rows + [Row(id="supported-99", claim="c", evidence="e", model_label="supported")]
    labels.assign_splits(more)
    assert {r.id: r.split for r in more if r.id in first} == first
    assert more[-1].split == "holdout"  # 1 new row: floor(1/3) = 0 dev


def test_split_refuses_an_unlabelled_row():
    with pytest.raises(LabelError, match="no label"):
        labels.assign_splits([Row(id="x", claim="c", evidence="e")])


def test_human_label_wins_in_the_resolved_label():
    r = Row(id="x", claim="c", evidence="e", model_label="supported", human_label="unsupported")
    labels.resolve([r])
    assert (r.label, r.label_source) == ("unsupported", "human")


def test_audit_picks_15_of_each_class_and_partly_counts_as_not_supported():
    rows = rows_of(supported=20, partly_supported=8, unsupported=8)
    picked = labels.audit_sample(rows)
    assert sum(r.model_label == "supported" for r in picked) == 15
    assert sum(r.model_label != "supported" for r in picked) == 15
    assert [r.id for r in labels.audit_sample(rows)] == [r.id for r in picked]


def test_audit_skips_rows_that_already_have_a_human_label():
    rows = rows_of(supported=40, unsupported=40)
    seen = labels.audit_sample(rows)
    for r in seen:
        r.human_label = r.model_label
    again = labels.audit_sample(rows)
    assert len(again) == 30
    assert not {r.id for r in again} & {r.id for r in seen}


def test_audit_short_class_after_excluding_labelled_rows_refuses():
    rows = rows_of(supported=20, unsupported=20)
    for r in rows[:6]:
        r.human_label = "supported"
    with pytest.raises(LabelError, match="labelled supported; the set has 14"):
        labels.audit_sample(rows)


def test_audit_refuses_naming_the_short_class():
    with pytest.raises(LabelError, match="not supported; the set has 14"):
        labels.audit_sample(rows_of(supported=20, partly_supported=7, unsupported=7))
    with pytest.raises(LabelError, match="labelled supported; the set has 3"):
        labels.audit_sample(rows_of(supported=3, unsupported=40))


def split_rows(split, **counts):
    rows = rows_of(**counts)
    for r in rows:
        r.id = f"{split}-{r.id}"
        r.split = split
    return rows


def test_audit_with_a_split_draws_only_from_that_split_and_skips_unsplit_rows():
    rows = split_rows("dev", supported=20, unsupported=20)
    rows += split_rows("holdout", supported=16, unsupported=16)
    rows += rows_of(supported=20, unsupported=20)  # no split
    picked = labels.audit_sample(rows, "holdout")
    assert len(picked) == 30
    assert all(r.split == "holdout" for r in picked)


def test_audit_short_class_in_a_split_names_the_split():
    rows = split_rows("dev", supported=20, unsupported=20)
    rows += split_rows("holdout", supported=20, unsupported=9)
    with pytest.raises(LabelError, match="not supported; the holdout split has 9"):
        labels.audit_sample(rows, "holdout")


def test_agreement_counts_partly_supported_as_not_supported():
    pairs = [("a", "supported", "supported"), ("b", "partly_supported", "unsupported")]
    assert labels.agreement(pairs)["agreed"] == 2
    assert labels.agreement([("c", "partly_supported", "supported")])["disagreements"] == ["c"]


def test_agreement_passes_at_27_of_30_and_not_at_26():
    def pairs(wrong):
        return [
            (str(i), "supported", "unsupported" if i < wrong else "supported") for i in range(30)
        ]

    assert labels.agreement(pairs(3))["passed"] is True
    assert labels.agreement(pairs(4)) == {
        "agreed": 26,
        "total": 30,
        "passed": False,
        "disagreements": ["0", "1", "2", "3"],
    }


def test_agreement_on_a_short_audit_never_passes():
    assert labels.agreement([("a", "supported", "supported")] * 5)["passed"] is False


def test_the_audit_file_hides_the_model_label(tmp_path):
    out = tmp_path / "audit.jsonl"
    labels.write_audit(out, rows_of(supported=1))
    assert json.loads(out.read_text()) == {
        "id": "supported-00",
        "claim": "c",
        "evidence": "e",
        "human_label": "",
    }


def seeded_set(tmp_path):
    p = tmp_path / "set.jsonl"
    labels.write_rows(p, rows_of(supported=20, unsupported=16))
    return p


def test_agree_copies_human_labels_and_writes_the_result_next_to_the_set(tmp_path):
    p = seeded_set(tmp_path)
    audit = tmp_path / "audit.jsonl"
    assert main(["labels", "audit", str(p), "--out", str(audit)]) == 0
    lines = [json.loads(line) for line in audit.read_text().splitlines()]
    for row in lines:
        row["human_label"] = "supported" if row["id"].startswith("supported") else "unsupported"
    lines[0]["human_label"] = (
        "unsupported" if lines[0]["id"].startswith("supported") else "supported"
    )
    audit.write_text("".join(json.dumps(r) + "\n" for r in lines))
    assert main(["labels", "agree", str(p), str(audit)]) == 0
    result = json.loads((tmp_path / "audit_result.json").read_text())
    assert (result["agreed"], result["total"], result["passed"]) == (29, 30, True)
    assert result["disagreements"] == [lines[0]["id"]]
    by_id = {r.id: r for r in labels.read_rows(p)}
    assert by_id[lines[0]["id"]].label_source == "human"
    assert by_id[lines[0]["id"]].label == lines[0]["human_label"]


def test_agree_rejects_an_unfilled_audit_and_leaves_the_set_alone(tmp_path, capsys):
    p = seeded_set(tmp_path)
    before = p.read_text()
    audit = tmp_path / "audit.jsonl"
    main(["labels", "audit", str(p), "--out", str(audit)])
    assert main(["labels", "agree", str(p), str(audit)]) == 1
    assert "human_label" in capsys.readouterr().err
    assert p.read_text() == before
    assert not (tmp_path / "audit_result.json").exists()


def test_a_misspelt_field_or_bad_label_is_an_error_not_a_silent_drop(tmp_path, capsys):
    p = tmp_path / "set.jsonl"
    p.write_text(
        json.dumps({"id": "x", "claim": "c", "evidence": "e", "modle_label": "supported"}) + "\n"
    )
    assert main(["labels", "split", str(p)]) == 1
    assert "set.jsonl:1" in capsys.readouterr().err


def test_export_samples_version_1_drafts_with_null_labels(tmp_path, monkeypatch):
    go(tmp_path)
    monkeypatch.setenv("RESEARCH_AGENT_DB", str(tmp_path / "data" / "r.sqlite"))
    out = tmp_path / "set.jsonl"
    assert main(["export", "--watch", "demo", "--out", str(out), "--n", "5"]) == 0
    (row,) = labels.read_rows(out)
    assert row.id.startswith(f"demo/{END}/")
    assert (row.claim, row.evidence) == ("Fixed.", "Fixed a crash.")
    assert (row.model_label, row.human_label, row.label, row.split, row.perturbed) == (
        None,
    ) * 4 + (False,)


def test_export_fills_the_release_fields_from_the_store(tmp_path, monkeypatch):
    go(tmp_path)
    monkeypatch.setenv("RESEARCH_AGENT_DB", str(tmp_path / "data" / "r.sqlite"))
    out = tmp_path / "set.jsonl"
    assert main(["export", "--watch", "demo", "--out", str(out)]) == 0
    (row,) = labels.read_rows(out)
    assert (row.release_tag, row.from_release_notes) == ("v1", True)


def test_export_refuses_to_overwrite_and_names_an_unknown_watch(tmp_path, monkeypatch, capsys):
    go(tmp_path)
    monkeypatch.setenv("RESEARCH_AGENT_DB", str(tmp_path / "data" / "r.sqlite"))
    out = tmp_path / "set.jsonl"
    assert main(["export", "--watch", "demo", "--out", str(out)]) == 0
    assert main(["export", "--watch", "demo", "--out", str(out)]) == 1
    assert "exists" in capsys.readouterr().err
    assert main(["export", "--watch", "nope", "--out", str(tmp_path / "b.jsonl")]) == 1
    assert "nope" in capsys.readouterr().err


def test_export_n_caps_the_sample_and_is_seeded(tmp_path, monkeypatch):
    go(tmp_path)
    db = tmp_path / "data" / "r.sqlite"
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    assert labels.export_drafts(db, "demo", a, n=1) == 1
    assert labels.export_drafts(db, "demo", b, n=1) == 1
    assert a.read_text() == b.read_text()
