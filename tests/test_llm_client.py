import json
import logging
import os
import threading
from types import SimpleNamespace

import httpx
import openai
import pytest
from openai.types.chat import ChatCompletion
from pydantic import BaseModel

from research_agent import config
from research_agent.config import ModelConfig
from research_agent.llm import client as client_mod
from research_agent.llm.client import LLMClient, client_for, client_for_model, estimate_cost


def make_response(
    content: str | None = "bug",
    finish_reason: str = "stop",
    prompt_tokens: int = 10,
    completion_tokens: int = 2,
    tool_calls: list[tuple[str, str, str]] | None = None,
) -> ChatCompletion:
    """tool_calls: (id, name, raw json arguments string), as the server sends them."""
    message: dict = {"role": "assistant", "content": content}
    if tool_calls:
        message["tool_calls"] = [
            {"id": i, "type": "function", "function": {"name": n, "arguments": a}}
            for i, n, a in tool_calls
        ]
    # validate a real sdk object so tests break if the response shape we rely on changes
    return ChatCompletion.model_validate(
        {
            "id": "x",
            "object": "chat.completion",
            "created": 0,
            "model": "qwen3.5:9b",
            "choices": [{"index": 0, "message": message, "finish_reason": finish_reason}],
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
        }
    )


class FakeCompletions:
    """Each call takes the next item of `script`: a response, or an exception to raise."""

    def __init__(self, *script):
        self.script = list(script)
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        item = self.script.pop(0) if len(self.script) > 1 else self.script[0]
        if isinstance(item, Exception):
            raise item
        return item


def fake_client(completions: FakeCompletions):
    return SimpleNamespace(chat=SimpleNamespace(completions=completions))


CFG = ModelConfig("qwen3.5:9b", "http://x/v1", "k", 120.0, 4096)
MSGS = [{"role": "user", "content": "hi"}]


def llm(*script, cfg: ModelConfig = CFG) -> tuple[LLMClient, FakeCompletions]:
    comp = FakeCompletions(*(script or (make_response(),)))
    return LLMClient(cfg, sdk=fake_client(comp)), comp


def json_lines(caplog) -> list[dict]:
    return [json.loads(r.getMessage()) for r in caplog.records if r.name == "research_agent.llm"]


@pytest.fixture(autouse=True)
def no_backoff(monkeypatch):
    monkeypatch.setattr(client_mod.time, "sleep", lambda s: None)


def test_chat_returns_result_with_parsed_none():
    c, _ = llm()
    r = c.chat(MSGS)
    assert (r.text, r.input_tokens, r.output_tokens, r.est_cost_usd) == ("bug", 10, 2, 0.0)
    assert r.parsed is None and r.tool_calls == []


def test_thinking_off_sends_reasoning_effort_none():
    c, comp = llm()
    c.chat(MSGS)
    c.chat(MSGS, thinking=True)
    assert comp.calls[0]["reasoning_effort"] == "none"
    assert "reasoning_effort" not in comp.calls[1]


def test_hosted_model_sends_no_reasoning_effort():
    cfg = ModelConfig("m", "http://x", "k", 120.0, None, hosted=True)
    c, comp = llm(cfg=cfg)
    c.chat(MSGS)
    assert "reasoning_effort" not in comp.calls[0]


def test_estimate_cost(monkeypatch):
    monkeypatch.setitem(config.PRICES_PER_1M, "paid", (1.0, 4.0))
    assert estimate_cost("paid", 1_000_000, 500_000) == pytest.approx(3.0)
    assert estimate_cost("unknown", 10, 10) is None


def test_logs_one_record_with_contract_fields(caplog):
    caplog.set_level(logging.INFO, logger="research_agent.llm")
    llm()[0].chat(MSGS)
    (line,) = json_lines(caplog)
    assert line["event"] == "llm_call"
    assert {"model", "input_tokens", "output_tokens", "latency_ms", "est_cost_usd"} <= set(line)


def test_tool_call_round_trip_parses_arguments():
    tools = [{"type": "function", "function": {"name": "fetch", "parameters": {}}}]
    c, comp = llm(make_response(content=None, tool_calls=[("c1", "fetch", '{"url": "http://a"}')]))
    r = c.chat(MSGS, tools=tools)
    assert comp.calls[0]["tools"] == tools
    assert [(t.id, t.name, t.arguments) for t in r.tool_calls] == [
        ("c1", "fetch", {"url": "http://a"})
    ]
    assert r.text == ""


@pytest.mark.parametrize("raw", ['{"url": "http://a', "", "[1]", "null"])
def test_malformed_tool_call_arguments_read_as_no_tool_call(raw, caplog):
    c, _ = llm(make_response(content="hm", tool_calls=[("c1", "fetch", raw)]))
    r = c.chat(MSGS, tools=[])
    assert r.tool_calls == [] and r.text == "hm"
    assert any("llm_tool_call_malformed" in m for m in caplog.messages)


def test_one_malformed_call_does_not_drop_the_good_one():
    calls = [("c1", "fetch", "{oops"), ("c2", "fetch", '{"url": "http://b"}')]
    r = llm(make_response(content=None, tool_calls=calls))[0].chat(MSGS, tools=[])
    assert [t.id for t in r.tool_calls] == ["c2"]


def test_tools_omitted_when_none():
    c, comp = llm()
    c.chat(MSGS)
    assert "tools" not in comp.calls[0]


class Verdict(BaseModel):
    ok: bool


def test_chat_structured_validates_or_returns_none(caplog):
    caplog.set_level(logging.INFO, logger="research_agent.llm")
    c, comp = llm(make_response('{"ok": true}'), make_response("not json"))
    assert c.chat_structured(MSGS, Verdict) == Verdict(ok=True)
    assert comp.calls[0]["response_format"]["json_schema"]["name"] == "Verdict"
    assert c.chat_structured(MSGS, Verdict) is None
    assert any(line["event"] == "llm_parse_failed" for line in json_lines(caplog))


def test_chat_with_schema_sets_parsed_and_port_routes_by_role():
    from research_agent.ports import LLMPort

    researcher, r_comp = llm(make_response('{"ok": true}'))
    critic, c_comp = llm(make_response("not json"))
    port = LLMPort({"researcher": researcher, "critic": critic})
    got = port.chat(branch="a/b", role="researcher", messages=MSGS, schema=Verdict)
    assert got.parsed == Verdict(ok=True) and not c_comp.calls
    bad = port.chat(branch="a/b", role="critic", messages=MSGS, schema=Verdict)
    assert bad.parsed is None and bad.text == "not json"
    assert len(r_comp.calls) == 1 and len(c_comp.calls) == 1


def test_context_length_warning(caplog):
    caplog.set_level(logging.INFO, logger="research_agent.llm")
    llm(make_response(prompt_tokens=4095))[0].chat(MSGS)
    assert not any(r.levelno == logging.WARNING for r in caplog.records)
    llm(make_response(prompt_tokens=4096))[0].chat(MSGS)
    assert [
        json.loads(r.getMessage())["event"] for r in caplog.records if r.levelno == logging.WARNING
    ] == ["llm_context_full"]


def test_cut_off_reply_is_logged_as_truncated(caplog):
    caplog.set_level(logging.INFO, logger="research_agent.llm")
    llm(make_response(content="", finish_reason="length"))[0].chat(MSGS, max_tokens=7)
    events = [json.loads(m) for m in caplog.messages]
    assert [e["event"] for e in events] == ["llm_call", "llm_truncated"]
    assert events[0]["finish_reason"] == "length" and events[1]["max_tokens"] == 7


def test_no_context_warning_when_length_unknown(caplog):
    cfg = ModelConfig("m", "http://x", "k", 120.0, None)
    llm(make_response(prompt_tokens=10**6), cfg=cfg)[0].chat(MSGS)
    assert not any(r.levelno == logging.WARNING for r in caplog.records)


def test_failure_is_logged_and_reraised(caplog):
    caplog.set_level(logging.INFO, logger="research_agent.llm")
    c, _ = llm(ValueError("boom"))
    with pytest.raises(ValueError):
        c.chat(MSGS)
    assert json_lines(caplog)[-1]["event"] == "llm_call_failed"


def conn_error():
    return openai.APIConnectionError(request=httpx.Request("POST", "http://x"))


def test_retries_transient_errors_then_succeeds():
    c, comp = llm(conn_error(), conn_error(), make_response())
    assert c.chat(MSGS).text == "bug"
    assert len(comp.calls) == 3


def test_gives_up_after_max_retries():
    c, comp = llm(conn_error())
    with pytest.raises(openai.APIConnectionError):
        c.chat(MSGS)
    assert len(comp.calls) == client_mod.MAX_RETRIES + 1


def test_semaphore_is_free_during_backoff(monkeypatch):
    monkeypatch.setattr(client_mod, "_SEM", threading.Semaphore(1))
    free = []

    def sleep(_):
        got = client_mod._SEM.acquire(blocking=False)
        free.append(got)
        if got:
            client_mod._SEM.release()

    monkeypatch.setattr(client_mod.time, "sleep", sleep)
    llm(conn_error(), make_response())[0].chat(MSGS)
    assert free == [True]


def test_semaphore_limits_concurrent_calls(monkeypatch):
    monkeypatch.setattr(client_mod, "_SEM", threading.Semaphore(2))
    lock = threading.Lock()
    state = {"now": 0, "peak": 0}

    class Slow:
        def create(self, **kwargs):
            with lock:
                state["now"] += 1
                state["peak"] = max(state["peak"], state["now"])
            # the autouse fixture stubs time.sleep, so wait on a real clock
            threading.Event().wait(0.05)
            with lock:
                state["now"] -= 1
            return make_response()

    c = LLMClient(CFG, sdk=SimpleNamespace(chat=SimpleNamespace(completions=Slow())))
    threads = [threading.Thread(target=c.chat, args=(MSGS,)) for _ in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert state["peak"] == 2


def clear_env(monkeypatch):
    for k in list(os.environ):
        if k.endswith(("_MODEL", "_BASE_URL", "_API_KEY", "_TIMEOUT_S", "_CONTEXT_LENGTH")):
            monkeypatch.delenv(k)


def test_client_for_defaults_to_local_ollama(monkeypatch):
    clear_env(monkeypatch)
    cfg = client_for("researcher").cfg
    assert cfg == ModelConfig("qwen3.5:9b", "http://localhost:11434/v1", "ollama", 120.0, 4096)


def test_client_for_selects_per_role(monkeypatch):
    clear_env(monkeypatch)
    monkeypatch.setenv("CRITIC_MODEL", "big")
    monkeypatch.setenv("CRITIC_BASE_URL", "http://hosted/v1")
    monkeypatch.setenv("CRITIC_API_KEY", "secret")
    monkeypatch.setenv("CRITIC_TIMEOUT_S", "30")
    monkeypatch.setenv("CRITIC_CONTEXT_LENGTH", "8192")
    assert client_for("critic").cfg == ModelConfig("big", "http://hosted/v1", "secret", 30.0, 8192)
    assert client_for("researcher").cfg.model == "qwen3.5:9b"


def test_client_for_rejects_unknown_role():
    with pytest.raises(ValueError):
        client_for("judge")


def test_client_for_model_bare_name_is_local(monkeypatch):
    clear_env(monkeypatch)
    cfg = client_for_model("gpt-oss:20b").cfg
    assert (cfg.model, cfg.base_url) == ("gpt-oss:20b", "http://localhost:11434/v1")


def test_client_for_model_colon_name_stays_ollama_without_provider_env(monkeypatch):
    clear_env(monkeypatch)
    cfg = client_for_model("qwen3.5:9b").cfg
    assert (cfg.model, cfg.base_url) == ("qwen3.5:9b", "http://localhost:11434/v1")


def test_client_for_model_provider_reads_env(monkeypatch):
    clear_env(monkeypatch)
    monkeypatch.setenv("ACME_BASE_URL", "http://acme/v1")
    monkeypatch.setenv("ACME_API_KEY", "sk")
    cfg = client_for_model("acme:big-1").cfg
    assert (cfg.model, cfg.base_url, cfg.api_key) == ("big-1", "http://acme/v1", "sk")
    assert cfg.hosted


def test_client_for_model_local_is_not_hosted(monkeypatch):
    clear_env(monkeypatch)
    assert not client_for_model("qwen3.5:9b").cfg.hosted


def test_client_for_model_provider_without_key_is_an_error(monkeypatch):
    clear_env(monkeypatch)
    monkeypatch.setenv("ACME_BASE_URL", "http://acme/v1")
    with pytest.raises(ValueError):
        client_for_model("acme:big-1")
