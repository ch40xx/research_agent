import os
from dataclasses import dataclass
from typing import Literal

Role = Literal["researcher", "critic"]
ROLES = ("researcher", "critic")

LOCAL_BASE_URL = "http://localhost:11434/v1"
DEFAULT_MODEL = "qwen3.5:9b"
DEFAULT_TIMEOUT_S = 120.0
DEFAULT_CONTEXT_LENGTH = 4096

# usd per 1M tokens (input, output). local models are free to run; hosted prices get added
# only when a hosted model is actually used, with the source noted next to the entry.
PRICES_PER_1M: dict[str, tuple[float, float]] = {
    "qwen3.5:9b": (0.0, 0.0),
    "gpt-oss:20b": (0.0, 0.0),
}


@dataclass(frozen=True)
class ModelConfig:
    model: str
    base_url: str
    api_key: str
    timeout_s: float
    # None = unknown, so no overflow warning
    context_length: int | None
    # hosted providers may reject a request that disables reasoning, so the client omits the knob
    # shortcut: role_config never sets this, set it there when a role goes hosted
    hosted: bool = False


def role_config(role: str) -> ModelConfig:
    if role not in ROLES:
        raise ValueError(f"unknown role {role!r}; expected one of {ROLES}")
    p = role.upper()
    return ModelConfig(
        model=os.getenv(f"{p}_MODEL", DEFAULT_MODEL),
        base_url=os.getenv(f"{p}_BASE_URL", LOCAL_BASE_URL),
        # ollama ignores the key, but the openai client refuses to start without one
        api_key=os.getenv(f"{p}_API_KEY", "ollama"),
        timeout_s=float(os.getenv(f"{p}_TIMEOUT_S", DEFAULT_TIMEOUT_S)),
        context_length=int(os.getenv(f"{p}_CONTEXT_LENGTH", DEFAULT_CONTEXT_LENGTH)),
    )


def spec_config(spec: str) -> ModelConfig:
    """`provider:name` when <PROVIDER>_BASE_URL is set; else the whole string is an ollama name.

    Ollama names carry colons themselves (`qwen3.5:9b`), so the prefix only counts as a provider
    when the env says so.
    """
    provider, sep, name = spec.partition(":")
    base_url = os.getenv(f"{provider.upper()}_BASE_URL") if sep else None
    if base_url:
        key = os.getenv(f"{provider.upper()}_API_KEY")
        if not key:
            raise ValueError(
                f"{provider.upper()}_BASE_URL is set but {provider.upper()}_API_KEY is not"
            )
        # shortcut: no context-length warning for hosted models, add a per-provider var if needed
        return ModelConfig(name, base_url, key, DEFAULT_TIMEOUT_S, None, hosted=True)
    return ModelConfig(spec, LOCAL_BASE_URL, "ollama", DEFAULT_TIMEOUT_S, DEFAULT_CONTEXT_LENGTH)
