import json
import logging
import subprocess
import threading

from pydantic import BaseModel

from research_agent.llm import client as C

MSG = [{"role": "user", "content": "hello"}]


class Verdict(BaseModel):
    verdict: str
    reason: str


def setup(monkeypatch, fake, role="researcher", **env):
    p = role.upper()
    monkeypatch.setenv(f"{p}_BASE_URL", fake.url)
    monkeypatch.setenv(f"{p}_API_KEY", "k-" + role)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    return C.client_for(role)


def test_cli_help():
    r = subprocess.run(["uv", "run", "research-agent", "--help"], capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip()


def test_chat_result_fields(monkeypatch, fake):
    c = setup(monkeypatch, fake, RESEARCHER_MODEL="some-model")
    r = c.chat(MSG)
    assert r.text == "hi"
    assert r.tool_calls == []
    assert r.parsed is None
    assert (r.input_tokens, r.output_tokens) == (10, 5)
    assert r.model == "some-model"
    assert r.est_cost_usd is None  # unknown model
    assert fake.requests[0]["json"]["model"] == "some-model"
    assert fake.requests[0]["auth"] == "Bearer k-researcher"


def test_per_role_selection(monkeypatch, fake):
    monkeypatch.setenv("RESEARCHER_MODEL", "rm")
    monkeypatch.setenv("CRITIC_MODEL", "cm")
    monkeypatch.setenv("RESEARCHER_BASE_URL", fake.url)
    monkeypatch.setenv("CRITIC_BASE_URL", fake.url)
    monkeypatch.setenv("RESEARCHER_API_KEY", "rk")
    monkeypatch.setenv("CRITIC_API_KEY", "ck")
    C.client_for("researcher").chat(MSG)
    C.client_for("critic").chat(MSG)
    a, b = fake.requests
    assert (a["json"]["model"], a["auth"]) == ("rm", "Bearer rk")
    assert (b["json"]["model"], b["auth"]) == ("cm", "Bearer ck")


def test_client_for_model_provider(monkeypatch, fake):
    monkeypatch.setenv("ACME_BASE_URL", fake.url)
    monkeypatch.setenv("ACME_API_KEY", "acme-key")
    r = C.client_for_model("acme:big-model").chat(MSG)
    assert fake.requests[0]["json"]["model"] == "big-model"
    assert fake.requests[0]["auth"] == "Bearer acme-key"
    assert r.text == "hi"


def test_tool_call_round_trip(monkeypatch, fake):
    c = setup(monkeypatch, fake)
    args = {"query": "x", "n": 2}
    fake.reply = {
        "content": None,
        "tool_calls": [
            {
                "id": "call_1",
                "type": "function",
                "function": {"name": "search", "arguments": json.dumps(args)},
            }
        ],
    }
    tools = [
        {
            "type": "function",
            "function": {
                "name": "search",
                "description": "d",
                "parameters": {"type": "object", "properties": {"query": {"type": "string"}}},
            },
        }
    ]
    r = c.chat(MSG, tools=tools)
    assert fake.requests[0]["json"]["tools"] == tools
    assert len(r.tool_calls) == 1
    t = r.tool_calls[0]
    assert (t.id, t.name, t.arguments) == ("call_1", "search", args)
    assert r.parsed is None


def test_chat_structured_valid_and_invalid(monkeypatch, fake):
    c = setup(monkeypatch, fake)
    fake.reply = {"content": json.dumps({"verdict": "supported", "reason": "r"})}
    assert c.chat_structured(MSG, Verdict) == Verdict(verdict="supported", reason="r")
    fake.reply = {"content": "not json at all"}
    assert c.chat_structured(MSG, Verdict) is None
    fake.reply = {"content": json.dumps({"verdict": "supported"})}
    assert c.chat_structured(MSG, Verdict) is None


def _records(caplog):
    return [r for r in caplog.records if r.name.startswith("research_agent")]


def test_log_record_fields(monkeypatch, fake, caplog):
    c = setup(monkeypatch, fake, RESEARCHER_MODEL="some-model")
    with caplog.at_level(logging.DEBUG):
        c.chat(MSG)
    recs = _records(caplog)
    assert recs
    blob = [dict(r.__dict__) | {"_msg": r.getMessage()} for r in recs]
    for f in ("model", "input_tokens", "output_tokens", "latency_ms", "est_cost_usd"):
        assert any(f in b or f in b["_msg"] for b in blob), f


def test_context_length_warning(monkeypatch, fake, caplog):
    fake.usage = (50, 1)
    c = setup(monkeypatch, fake, RESEARCHER_CONTEXT_LENGTH="50")
    with caplog.at_level(logging.DEBUG):
        c.chat(MSG)
    assert any(r.levelno == logging.WARNING for r in _records(caplog))


def test_no_warning_below_context(monkeypatch, fake, caplog):
    fake.usage = (49, 1)
    c = setup(monkeypatch, fake, RESEARCHER_CONTEXT_LENGTH="50")
    with caplog.at_level(logging.DEBUG):
        c.chat(MSG)
    assert not any(r.levelno >= logging.WARNING for r in _records(caplog))


def _run_parallel(clients):
    ts = [threading.Thread(target=c.chat, args=(MSG,)) for c in clients]
    [t.start() for t in ts]
    [t.join() for t in ts]


def test_semaphore_default_serial(monkeypatch, fake):
    fake.delay = 0.15
    c = setup(monkeypatch, fake)
    _run_parallel([c] * 4)
    assert len(fake.requests) == 4
    assert fake.max_active == 1


def test_semaphore_concurrency_two():
    # env must be set before import: setting it after import is not honoured (spec-gap)
    import os
    import sys

    r = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            __file__,
            "-k",
            "test_semaphore_two_inner",
        ],
        capture_output=True,
        text=True,
        env={**os.environ, "LLM_MAX_CONCURRENCY": "2"},
    )
    assert r.returncode == 0, r.stdout[-500:]


def test_semaphore_two_inner(monkeypatch, fake):
    import os

    if os.environ.get("LLM_MAX_CONCURRENCY") != "2":
        return
    fake.delay = 0.15
    monkeypatch.setenv("LLM_MAX_CONCURRENCY", "2")
    c = setup(monkeypatch, fake)
    _run_parallel([c] * 4)
    assert fake.max_active == 2


def test_semaphore_client_wide(monkeypatch, fake):
    fake.delay = 0.15
    a = setup(monkeypatch, fake)
    monkeypatch.setenv("CRITIC_BASE_URL", fake.url)
    b = C.client_for("critic")
    _run_parallel([a, b, a, b])
    assert fake.max_active == 1
