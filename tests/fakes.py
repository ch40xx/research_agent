"""Scripted ports for tests. They answer from canned data and never touch the network."""

import json
from collections import Counter
from datetime import UTC, datetime

from pydantic import BaseModel

from research_agent.claims import CriticReply, MarkedDetail
from research_agent.ports import ChatResult, Page, Release, ToolCall, WebError


def reply(
    text: str = "", tool_calls: list[ToolCall] | None = None, parsed: BaseModel | None = None
) -> ChatResult:
    return ChatResult(
        text=text,
        model="fake",
        input_tokens=0,
        output_tokens=0,
        est_cost_usd=0.0,
        tool_calls=tool_calls or [],
        parsed=parsed,
    )


def marked(verdict: str = "supported", reason: str = "ok", messages=None) -> CriticReply:
    """The Critic reply whose marks make the Verdict rule give `verdict`; `reason` is a Detail.

    Pass the Critic `messages` so a supported Detail repeats the Claim: its digits are then
    covered, or the coverage check would stop the Claim being supported.
    """
    stated = verdict == "supported"
    text = reason
    if stated and messages:
        text = f"{reason} {json.loads(messages[-1]['content'])['claim']}"
    details = [MarkedDetail(detail=text, stated=stated)]
    if verdict == "partly_supported":
        details.append(MarkedDetail(detail="ok", stated=True))
    return CriticReply(details=details)


# a script that fails Discovery, for runs where "every Seed and Discovery failed" must hold
DISCOVERY_DOWN: dict[tuple[str, str, int], ChatResult | Exception] = {
    ("discovery", "researcher", 1): ConnectionError("down")
}


class FakeLLM:
    """`script` maps (branch, role, turn) to a reply or an exception to raise.

    The turn counts from 1 per (branch, role), the same key the replayer will use.
    """

    def __init__(self, script: dict[tuple[str, str, int], ChatResult | Exception]):
        self.script = script
        self.turns: Counter[tuple[str, str]] = Counter()
        self.calls: list[dict] = []

    def chat(self, *, branch, role, messages, tools=None, schema=None) -> ChatResult:
        if (branch, role) == ("discovery", "researcher") and not any(
            k[:2] == (branch, role) for k in self.script
        ):
            # Seed tests needn't script Discovery: it finds nothing and stays out of `calls`
            return reply(tool_calls=[ToolCall("t0", "submit_claims", {"claims": []})])
        self.turns[branch, role] += 1
        key = (branch, role, self.turns[branch, role])
        self.calls.append({"key": key, "messages": messages, "tools": tools, "schema": schema})
        if key not in self.script:
            raise KeyError(f"FakeLLM has no reply for {key}")
        item = self.script[key]
        if isinstance(item, Exception):
            raise item
        return item


def release(
    tag: str, published: str, *, draft=False, prerelease=False, body="", name=""
) -> Release:
    return Release(
        tag=tag,
        url=f"https://github.com/x/y/releases/tag/{tag}",
        published_at=datetime.fromisoformat(published).replace(tzinfo=UTC),
        body=body,
        draft=draft,
        prerelease=prerelease,
        name=name,
    )


class FakeWeb:
    """`releases` maps a Seed to its Releases (or a WebError to raise); a missing Seed has none."""

    def __init__(
        self,
        releases: dict[str, list[Release] | WebError] | None = None,
        pages: dict[str, Page] | None = None,
        searches: dict[str, list[str]] | None = None,
    ):
        self._releases = releases or {}
        self._pages = pages or {}
        self._searches = searches or {}

    def releases(self, seed: str, since: datetime) -> list[Release]:
        item = self._releases.get(seed, [])
        if isinstance(item, WebError):
            raise item
        return [r for r in item if r.published_at > since]

    def fetch(self, url: str) -> Page:
        if url not in self._pages:
            raise WebError("NotFound", url)
        return self._pages[url]

    def search(self, query: str) -> list[str]:
        if query not in self._searches:
            raise WebError("NotFound", query)
        return self._searches[query][:5]
