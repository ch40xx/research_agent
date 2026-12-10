from research_agent.llm import client as C

MSG = [{"role": "user", "content": "hello"}]


def hosted(monkeypatch, fake):
    monkeypatch.setenv("ACME_BASE_URL", fake.url)
    monkeypatch.setenv("ACME_API_KEY", "k")
    return C.client_for_model("acme:big-model")


def local(monkeypatch, fake):
    monkeypatch.setenv("RESEARCHER_BASE_URL", fake.url)
    monkeypatch.setenv("RESEARCHER_API_KEY", "k")
    monkeypatch.setenv("RESEARCHER_MODEL", "qwen3.5:9b")
    return C.client_for("researcher")


def test_hosted_sends_no_reasoning_effort(monkeypatch, fake):
    hosted(monkeypatch, fake).chat(MSG)
    assert "reasoning_effort" not in fake.requests[0]["json"]


def test_local_role_keeps_reasoning_none(monkeypatch, fake):
    local(monkeypatch, fake).chat(MSG)
    assert fake.requests[0]["json"].get("reasoning_effort") == "none"


def test_local_thinking_true_unchanged(monkeypatch, fake):
    local(monkeypatch, fake).chat(MSG, thinking=True)
    assert fake.requests[0]["json"].get("reasoning_effort") != "none"


def test_hosted_thinking_true_no_none(monkeypatch, fake):
    hosted(monkeypatch, fake).chat(MSG, thinking=True)
    assert fake.requests[0]["json"].get("reasoning_effort") != "none"


def test_hosted_other_fields_intact(monkeypatch, fake):
    hosted(monkeypatch, fake).chat(MSG)
    j = fake.requests[0]["json"]
    assert j["model"] == "big-model" and j["messages"] == MSG
    assert fake.requests[0]["auth"] == "Bearer k"
