"""Slice 10: CLI replay, offline. Everything runs as a subprocess with sockets blocked.

The recording value shapes are not pinned by the spec (only keys and the error shape), so the
tests serve responses lazily: run, read the missing key from the message, add it, re-run.
"""

import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
END = "2026-12-06"
BODY = "Adds durable execution to graphs. Fixes a crash on resume."
REL_URL = "https://github.com/o/a/releases/tag/v1"
CLAIM = "Graphs now support durable execution."
POST = "https://example.com/post"
POST_TEXT = "Acme Agents shipped a new planner this week. It plans in parallel."
DCLAIM = "Acme Agents shipped a parallel planner."
KEY_RE = re.compile(r"((?:releases|fetch|search)\|\S+|[\w./-]+\|(?:researcher|critic)\|\d+)")

BLOCK = (
    "import socket\n"
    "def _no(*a, **k):\n    raise OSError('network blocked by test')\n"
    "socket.socket.connect = _no\nsocket.socket.connect_ex = _no\n"
)


def toml(tmp_path, seeds=("o/a",), name="w1"):
    p = tmp_path / "watch.toml"
    s = ", ".join(f'"{x}"' for x in seeds)
    p.write_text(f'name = "{name}"\ntopic = "agents"\nseeds = [{s}]\n')
    return p


def reply(text="", tool_calls=(), parsed=None):
    return {
        "text": text,
        "tool_calls": list(tool_calls),
        "parsed": parsed,
        "model": "fake",
        "input_tokens": 10,
        "output_tokens": 5,
        "est_cost_usd": None,
    }


def call(name, args, i="c1"):
    return {"id": i, "name": name, "arguments": args}


def submit(*claims):
    return reply(tool_calls=[call("submit_claims", {"claims": list(claims)})])


SEED_CLAIM = {
    "id": None,
    "text": CLAIM,
    "source_url": REL_URL,
    "evidence": "Adds durable execution to graphs.",
    "release_tag": "v1",
}
DISC_CLAIM = {
    "id": None,
    "text": DCLAIM,
    "source_url": POST,
    "evidence": "Acme Agents shipped a new planner this week.",
    "release_tag": None,
}
SUPPORTED = reply(
    text='{"details": [{"detail": "ok", "stated": true}]}',
    parsed={"details": [{"detail": "ok", "stated": True}]},
)


def happy(key, discovery=False, seeds=("o/a",)):
    """Default recordings for one Seed o/a with one Release, and an empty or one-claim Discovery."""
    kind, _, rest = key.partition("|")
    if kind == "releases":
        seed = rest.split("|")[0]
        rel = {
            "tag": "v1",
            "url": REL_URL,
            "published_at": "2026-12-03T12:00:00+00:00",
            "body": BODY,
            "draft": False,
            "prerelease": False,
        }
        return [rel] if seed == "o/a" else []
    if kind == "fetch":
        return {"url": rest, "final_url": rest, "text": POST_TEXT}
    if kind == "search":
        return []
    branch, role, turn = key.split("|")
    if role == "critic":
        return SUPPORTED
    if branch == "o/a" and turn == "1":
        return submit(SEED_CLAIM)
    if branch == "discovery" and discovery:
        if turn == "1":
            return reply(tool_calls=[call("fetch", {"url": POST})])
        if turn == "2":
            return submit(DISC_CLAIM)
    if branch == "discovery" and turn == "1":
        return submit()
    return reply(text="done")


def run(tmp_path, rdir, args=(), env_extra=None, cwd=None, toml_path=None, db=True):
    sc = tmp_path / "sc"
    sc.mkdir(exist_ok=True)
    (sc / "sitecustomize.py").write_text(BLOCK)
    import os

    env = dict(os.environ)
    env["PYTHONPATH"] = str(sc)
    if db:
        env["RESEARCH_AGENT_DB"] = str(tmp_path / "store.sqlite")
    else:
        env.pop("RESEARCH_AGENT_DB", None)
    env.update(env_extra or {})
    cmd = [
        "uv", "run", "--project", str(REPO), "research-agent", "run",
        str(toml_path or toml(tmp_path)), "--end-date", END,
        *([] if rdir is None else ["--replay", str(rdir)]), *args,
    ]  # fmt: skip
    return subprocess.run(
        cmd, cwd=cwd or tmp_path, env=env, capture_output=True, text=True, timeout=120
    )


def write(rdir, llm, web):
    rdir.mkdir(exist_ok=True)
    (rdir / "llm.json").write_text(json.dumps(llm))
    (rdir / "web.json").write_text(json.dumps(web))


def drive(tmp_path, responder=happy, overrides=None, **kw):
    """Run until no key is missing, serving each missing key lazily. Returns (proc, llm, web)."""
    rdir = tmp_path / "rec"
    llm, web = {}, {}
    overrides = overrides or {}
    last = None
    for _ in range(40):
        write(rdir, llm, web)
        last = run(tmp_path, rdir, **kw)
        if last.returncode == 0:
            return last, llm, web
        m = KEY_RE.search(last.stdout + last.stderr)
        if not m:
            return last, llm, web
        key = m.group(1).rstrip(".,:;'\")")
        if key in llm or key in web:
            return last, llm, web
        val = overrides[key] if key in overrides else responder(key)
        (web if key.split("|")[0] in ("releases", "fetch", "search") else llm)[key] = val
    return last, llm, web


def report(tmp_path, name="w1"):
    return tmp_path / "reports" / name / f"{END}.md"


def test_replay_success(tmp_path):
    p, llm, web = drive(tmp_path)
    assert p.returncode == 0, p.stderr
    md = report(tmp_path).read_text()
    assert CLAIM in md and "### v1" in md and "## o/a" in md
    assert "### Cost" in md


def test_llm_keys_count_turns_from_one_per_branch_and_role(tmp_path):
    p, llm, web = drive(tmp_path)
    assert p.returncode == 0
    assert "o/a|researcher|1" in llm and "o/a|critic|1" in llm
    assert "discovery|researcher|1" in llm
    assert not any(k.endswith("|0") for k in llm)


def test_web_keys_have_documented_shape(tmp_path):
    p, llm, web = drive(tmp_path)
    assert any(k.startswith("releases|o/a|") for k in web)


def test_stored_run(tmp_path):
    drive(tmp_path)
    con = sqlite3.connect(tmp_path / "store.sqlite")
    assert con.execute("select count(*) from runs").fetchone()[0] == 1
    (md,) = con.execute("select report_md from runs").fetchone()
    assert md == report(tmp_path).read_text()
    texts = [r[0] for r in con.execute("select text from claims")]
    assert CLAIM in texts


def test_rerun_replaces_not_duplicates(tmp_path):
    drive(tmp_path)
    p = run(tmp_path, tmp_path / "rec")
    assert p.returncode == 0, p.stderr
    con = sqlite3.connect(tmp_path / "store.sqlite")
    assert con.execute("select count(*) from runs").fetchone()[0] == 1
    assert con.execute("select count(*) from claims where text=?", (CLAIM,)).fetchone()[0] == 1


def test_discovery_found_this_week(tmp_path):
    p, llm, web = drive(tmp_path, responder=lambda k: happy(k, discovery=True))
    assert p.returncode == 0, p.stderr
    md = report(tmp_path).read_text()
    assert "## Found this week" in md
    assert DCLAIM in md.split("## Found this week")[1]


def test_empty_discovery_says_nothing_found(tmp_path):
    p, *_ = drive(tmp_path)
    assert "Nothing found." in report(tmp_path).read_text()


def test_missing_llm_key_aborts_and_names_key(tmp_path):
    rdir = tmp_path / "rec"
    web = {"releases|x|y": 1}
    p, llm, web = drive(tmp_path)  # full recording first
    old = report(tmp_path).read_text()
    del llm["o/a|critic|1"]
    write(rdir, llm, web)
    p = run(tmp_path, rdir)
    assert p.returncode != 0
    assert "o/a|critic|1" in p.stdout + p.stderr
    assert report(tmp_path).read_text() == old
    con = sqlite3.connect(tmp_path / "store.sqlite")
    assert con.execute("select count(*) from runs").fetchone()[0] == 1


def test_missing_researcher_key_not_isolated_by_branch(tmp_path):
    p, llm, web = drive(tmp_path)
    del llm["o/a|researcher|1"]
    write(tmp_path / "rec", llm, web)
    p = run(tmp_path, tmp_path / "rec")
    assert p.returncode != 0
    assert "o/a|researcher|1" in p.stdout + p.stderr


def test_missing_web_key_aborts_with_no_report(tmp_path):
    rdir = tmp_path / "rec"
    write(rdir, {}, {})
    p = run(tmp_path, rdir)
    assert p.returncode != 0
    assert "releases|o/a|" in p.stdout + p.stderr
    assert not report(tmp_path).exists()


def test_missing_fetch_key_aborts(tmp_path):
    p, llm, web = drive(tmp_path, responder=lambda k: happy(k, discovery=True))
    del web[f"fetch|{POST}"]
    write(tmp_path / "rec", llm, web)
    p = run(tmp_path, tmp_path / "rec")
    assert p.returncode != 0
    assert f"fetch|{POST}" in p.stdout + p.stderr


def test_all_failed_exits_nonzero_and_keeps_old_report(tmp_path):
    p, llm, web = drive(tmp_path)
    old = report(tmp_path).read_text()
    rk = next(k for k in web if k.startswith("releases|"))
    web[rk] = {"error": {"kind": "HTTPStatusError", "message": "503"}}
    llm["discovery|researcher|1"] = {"error": {"kind": "APIError", "message": "down"}}
    write(tmp_path / "rec", llm, web)
    p = run(tmp_path, tmp_path / "rec")
    assert p.returncode != 0
    assert report(tmp_path).read_text() == old
    con = sqlite3.connect(tmp_path / "store.sqlite")
    assert con.execute("select report_md from runs").fetchone()[0] == old


def test_all_failed_first_run_writes_nothing(tmp_path):
    rk = None
    p, llm, web = drive(tmp_path)
    rk = next(k for k in web if k.startswith("releases|"))
    web[rk] = {"error": {"kind": "HTTPStatusError", "message": "503"}}
    llm["discovery|researcher|1"] = {"error": {"kind": "APIError", "message": "down"}}
    (tmp_path / "reports" / "w1" / f"{END}.md").unlink()
    (tmp_path / "store.sqlite").unlink()
    write(tmp_path / "rec", llm, web)
    p = run(tmp_path, tmp_path / "rec")
    assert p.returncode != 0
    assert not report(tmp_path).exists()


def test_web_error_replayed_as_same_weberror_in_footer(tmp_path):
    p, llm, web = drive(tmp_path)
    rk = next(k for k in web if k.startswith("releases|"))
    web[rk] = {"error": {"kind": "WeirdKind", "message": "nope"}}
    write(tmp_path / "rec", llm, web)
    p = run(tmp_path, tmp_path / "rec")
    assert p.returncode == 0, p.stderr  # discovery still produced a Report
    md = report(tmp_path).read_text()
    assert "### Failed" in md and "o/a: WebError" in md


def test_db_env_override(tmp_path):
    target = tmp_path / "elsewhere" / "x.sqlite"
    p, *_ = drive(tmp_path, env_extra={"RESEARCH_AGENT_DB": str(target)})
    assert p.returncode == 0, p.stderr
    assert target.exists()


def test_default_db_path_is_cwd_data(tmp_path):
    work = tmp_path / "cwd"
    work.mkdir()
    p, *_ = drive(tmp_path, cwd=work, db=False)
    assert p.returncode == 0, p.stderr
    assert (work / "data" / "research_agent.sqlite").exists()
    assert (work / "reports" / "w1" / f"{END}.md").exists()


def test_invalid_watch_file_exits_nonzero(tmp_path):
    bad = tmp_path / "bad.toml"
    bad.write_text('name = "w1"\ntopic = "t"\nseeds = ["o/a"]\nbogus = 1\n')
    write(tmp_path / "rec", {}, {})
    p = run(tmp_path, tmp_path / "rec", toml_path=bad)
    assert p.returncode != 0
    assert not report(tmp_path).exists()


def test_record_and_replay_together_rejected(tmp_path):
    write(tmp_path / "rec", {}, {})
    p = run(tmp_path, tmp_path / "rec", args=["--record", str(tmp_path / "other")])
    assert p.returncode != 0
    assert not report(tmp_path).exists()


def test_replay_does_not_modify_recordings(tmp_path):
    p, llm, web = drive(tmp_path)
    a = (tmp_path / "rec" / "llm.json").read_text()
    b = (tmp_path / "rec" / "web.json").read_text()
    run(tmp_path, tmp_path / "rec")
    assert (tmp_path / "rec" / "llm.json").read_text() == a
    assert (tmp_path / "rec" / "web.json").read_text() == b


def test_network_is_blocked_in_harness(tmp_path):
    sc = tmp_path / "sc"
    sc.mkdir()
    (sc / "sitecustomize.py").write_text(BLOCK)
    r = subprocess.run(
        [sys.executable, "-c", "import socket;socket.socket().connect(('127.0.0.1',9))"],
        env={"PYTHONPATH": str(sc), "PATH": ""},
        capture_output=True,
        text=True,
    )
    assert "network blocked" in r.stderr


def test_cli_help_lists_flags(tmp_path):
    r = subprocess.run(
        ["uv", "run", "--project", str(REPO), "research-agent", "run", "--help"],
        capture_output=True,
        text=True,
    )
    assert "--record" in r.stdout and "--replay" in r.stdout and "--end-date" in r.stdout
