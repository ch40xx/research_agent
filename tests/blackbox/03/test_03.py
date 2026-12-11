import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "02b"))
from fakes import marked  # noqa: E402
from test_02b import LLM, claim, go, rel, res, submit  # noqa: E402

RELS = {"o/a": [rel("o/a")]}
ID = "o/a-1"


def rev(**kw):
    c = claim(**kw)
    c["id"] = ID
    return c


def script(*turns):
    # turn n -> turns[n-1]; after that reply with no tool call
    return lambda b, n: turns[n - 1] if n <= len(turns) else res("done")


def verdicts(*vs):
    it = iter(vs)
    return lambda m: next(it)


def always(v, reason):
    return lambda m: marked(v, reason, m)


def footer(md):
    return md.split("\n---\n", 1)[1] if "\n---\n" in md else md


def body(md):
    return md.split("\n---\n")[0]


def test_rejected_three_times_is_dropped_and_listed(tmp_path):
    llm = LLM(
        script(submit(claim("Ta")), submit(rev(text="Tb")), submit(rev(text="Tc"))),
        always("unsupported", "nope"),
    )
    r = go(tmp_path, llm, RELS)
    c = r.claims[0]
    assert (c.status, c.version, c.last_reason, c.rejected_by) == (
        "dropped",
        3,
        "not stated in Evidence: nope",
        "critic",
    )
    assert llm.n("critic") == 3
    assert "Tc: not stated in Evidence: nope (critic)" in footer(r.report_md)
    assert "Dropped" in footer(r.report_md)
    assert "Tc" not in body(r.report_md)


def test_never_more_than_three_checks(tmp_path):
    llm = LLM(
        lambda b, n: submit(claim("X")) if n == 1 else submit(rev(text=f"X{n}")),
        always("unsupported", "nope"),
    )
    r = go(tmp_path, llm, RELS)
    assert len(r.claims[0].checks) == 3
    assert r.claims[0].status == "dropped"


def test_rejected_once_then_fixed_is_kept_v2(tmp_path):
    v = verdicts(
        marked("unsupported", "too vague"),
        marked("supported", "ok"),
    )
    llm = LLM(script(submit(claim("old")), submit(rev(text="new"))), v)
    r = go(tmp_path, llm, RELS)
    c = r.claims[0]
    assert (c.id, c.status, c.version, c.text) == (ID, "supported", 2, "new")
    assert [(k.by, k.result) for k in c.checks] == [
        ("critic", "unsupported"),
        ("critic", "supported"),
    ]
    assert "- new (" in body(r.report_md) and "old" not in r.report_md
    assert len(r.claims) == 1


def test_revision_turn_lists_id_and_reason(tmp_path):
    v = verdicts(
        marked("unsupported", "REASON-XYZ"),
        marked("supported", "ok"),
    )
    llm = LLM(script(submit(claim("old")), submit(rev(text="new"))), v)
    go(tmp_path, llm, RELS)
    rc = [c for c in llm.calls if c[1] == "researcher"]
    first, second = rc[0][2], rc[1][2]
    assert len(second) > len(first)
    added = json.dumps(second[len(first) :])
    assert ID in added and "REASON-XYZ" in added


def test_guard_rejection_goes_back_for_revision(tmp_path):
    llm = LLM(script(submit(claim("bad", ev="invented text")), submit(rev(text="good"))))
    r = go(tmp_path, llm, RELS)
    c = r.claims[0]
    assert c.status == "supported" and c.version == 2
    assert [(k.by, k.result) for k in c.checks] == [
        ("guard", "unsupported"),
        ("critic", "supported"),
    ]
    rc = [x for x in llm.calls if x[1] == "researcher"]
    assert "evidence not found in source" in json.dumps(rc[1][2])


def test_guard_rejected_three_times_dropped_by_guard(tmp_path):
    llm = LLM(
        script(
            submit(claim("a", ev="zzz")),
            submit(rev(text="b", ev="yyy")),
            submit(rev(text="c", ev="xxx")),
        )
    )
    r = go(tmp_path, llm, RELS)
    c = r.claims[0]
    assert (c.status, c.rejected_by, c.last_reason) == (
        "dropped",
        "guard",
        "evidence not found in source",
    )
    assert llm.n("critic") == 0
    assert "c: evidence not found in source (guard)" in footer(r.report_md)


def test_partly_supported_is_revised_then_dropped(tmp_path):
    llm = LLM(
        script(submit(claim("a")), submit(rev(text="b")), submit(rev(text="c"))),
        always("partly_supported", "half"),
    )
    r = go(tmp_path, llm, RELS)
    c = r.claims[0]
    assert c.status == "dropped" and len(c.checks) == 3
    assert "c: not stated in Evidence: half (critic)" in footer(r.report_md)
    assert "- c (" not in r.report_md


def test_omitted_id_is_withdrawn(tmp_path):
    llm = LLM(script(submit(claim("A")), submit()), always("unsupported", "meh"))
    r = go(tmp_path, llm, RELS)
    c = r.claims[0]
    assert c.status == "withdrawn" and c.version == 1
    assert llm.n("critic") == 1
    assert "A: not stated in Evidence: meh (withdrawn)" in footer(r.report_md)
    assert "- A (" not in r.report_md


def test_supported_claim_not_sent_back(tmp_path):
    def critic(m):
        bad = "BAD-ONE" in json.dumps(m)
        return marked("unsupported" if bad else "supported", "r", m)

    second = submit({**claim("BAD-ONE2"), "id": "o/a-2"})
    llm = LLM(script(submit(claim("GOOD"), claim("BAD-ONE")), second), critic)
    r = go(tmp_path, llm, RELS)
    by = {c.id: c for c in r.claims}
    assert by["o/a-1"].status == "supported" and by["o/a-1"].version == 1
    assert by["o/a-2"].version >= 2
    assert "- GOOD (" in r.report_md
