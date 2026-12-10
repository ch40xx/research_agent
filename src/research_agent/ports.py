"""The two test boundaries: every network call goes through an LLM or a Web port."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol

from pydantic import BaseModel

from research_agent.llm.client import ChatResult, LLMClient, ToolCall, client_for

__all__ = ["LLM", "ChatResult", "LLMPort", "Page", "Release", "ToolCall", "Web", "WebError"]


class LLM(Protocol):
    def chat(
        self,
        *,
        branch: str,
        role: Literal["researcher", "critic"],
        messages: list[dict],
        tools: list[dict] | None = None,
        schema: type[BaseModel] | None = None,
    ) -> ChatResult: ...


@dataclass
class Release:
    tag: str
    url: str
    published_at: datetime
    body: str
    draft: bool
    prerelease: bool
    # default so recordings made before ticket 14 still load
    name: str = ""


@dataclass
class Page:
    url: str
    final_url: str
    text: str


class WebError(Exception):
    def __init__(self, kind: str, message: str):
        super().__init__(f"{kind}: {message}")
        self.kind = kind
        self.message = message


class Web(Protocol):
    # every Release published after `since`, unfiltered (drafts and pre-releases included)
    def releases(self, seed: str, since: datetime) -> list[Release]: ...

    def fetch(self, url: str) -> Page: ...

    # at most 5 URLs
    def search(self, query: str) -> list[str]: ...


class LLMPort:
    """One client per role, so Researcher and Critic can run on different models."""

    def __init__(self, clients: dict[str, LLMClient] | None = None):
        self._clients = clients or {r: client_for(r) for r in ("researcher", "critic")}

    # `branch` keys logging, budget and replay; the real client has no use for it yet
    def chat(
        self,
        *,
        branch: str,
        role: Literal["researcher", "critic"],
        messages: list[dict],
        tools: list[dict] | None = None,
        schema: type[BaseModel] | None = None,
    ) -> ChatResult:
        return self._clients[role].chat(messages, tools, schema=schema)
