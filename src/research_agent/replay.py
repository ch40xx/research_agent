"""Record/replay wrappers for both ports (ADR-0014): responses only, under stable keys."""

import json
import threading
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel

from research_agent.ports import LLM, ChatResult, Page, Release, ToolCall, Web, WebError


class ReplayMiss(BaseException):
    """A key with no recording. BaseException on purpose: branch isolation, the Critic and the
    Highlights calls all catch `Exception`, and a miss must abort the run instead of being absorbed.
    """

    def __init__(self, key: str):
        super().__init__(f"replay miss: no recording for key {key!r}")
        self.key = key


class _Recording:
    """One json file of key -> response, rewritten on every put so a crashed run keeps its tape."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._path = path
        self._data: dict[str, object] = {}
        self._lock = threading.Lock()

    def put(self, key: str, value: object) -> None:
        with self._lock:
            self._data[key] = value
            self._path.write_text(json.dumps(self._data, indent=2))


class _Tape:
    def __init__(self, path: Path):
        self._data: dict[str, object] = json.loads(path.read_text()) if path.exists() else {}

    def get(self, key: str) -> object:
        if key not in self._data:
            raise ReplayMiss(key)
        return self._data[key]


def _error(kind: str, message: str) -> dict:
    return {"error": {"kind": kind, "message": message}}


class _Turns:
    """Turn numbers count from 1 per (branch, role); branches run in parallel threads."""

    def __init__(self):
        self._counts: Counter[tuple[str, str]] = Counter()
        self._lock = threading.Lock()

    def key(self, branch: str, role: str) -> str:
        with self._lock:
            self._counts[branch, role] += 1
            return f"{branch}|{role}|{self._counts[branch, role]}"


class RecordingLLM:
    # `key` lets the Critic eval name calls by model and row instead of branch turn
    def __init__(self, inner: LLM, directory: Path, key: Callable[[str, str], str] | None = None):
        self._inner = inner
        self._tape = _Recording(directory / "llm.json")
        self._key = key or _Turns().key

    def chat(self, *, branch, role, messages, tools=None, schema=None) -> ChatResult:
        key = self._key(branch, role)
        try:
            result = self._inner.chat(
                branch=branch, role=role, messages=messages, tools=tools, schema=schema
            )
        except Exception as exc:
            self._tape.put(key, _error(type(exc).__name__, str(exc)))
            raise
        self._tape.put(
            key,
            {
                **asdict(result),
                "parsed": result.parsed.model_dump(mode="json") if result.parsed else None,
            },
        )
        return result


class ReplayLLM:
    def __init__(self, directory: Path, key: Callable[[str, str], str] | None = None):
        self._tape = _Tape(directory / "llm.json")
        self._key = key or _Turns().key

    def chat(self, *, branch, role, messages, tools=None, schema: type[BaseModel] | None = None):
        item = self._tape.get(self._key(branch, role))
        if "error" in item:
            # a class of the recorded name, so the Report's error kind reads as it did live
            raise type(item["error"]["kind"], (Exception,), {})(item["error"]["message"])
        parsed = item["parsed"]
        return ChatResult(
            **{
                **item,
                "tool_calls": [ToolCall(**tc) for tc in item["tool_calls"]],
                # revalidated so replay exercises the schema against the recorded model output
                "parsed": schema.model_validate(parsed) if schema and parsed is not None else None,
            }
        )


def _release_json(r: Release) -> dict:
    return {**asdict(r), "published_at": r.published_at.isoformat()}


def _release(d: dict) -> Release:
    return Release(**{**d, "published_at": datetime.fromisoformat(d["published_at"])})


def _releases_key(seed: str, since: datetime) -> str:
    return f"releases|{seed}|{since.isoformat()}"


class RecordingWeb:
    def __init__(self, inner: Web, directory: Path):
        self._inner = inner
        self._tape = _Recording(directory / "web.json")

    def _record(self, key: str, call, encode):
        try:
            result = call()
        except WebError as exc:
            self._tape.put(key, _error(exc.kind, exc.message))
            raise
        self._tape.put(key, encode(result))
        return result

    def releases(self, seed: str, since: datetime) -> list[Release]:
        return self._record(
            _releases_key(seed, since),
            lambda: self._inner.releases(seed, since),
            lambda rs: [_release_json(r) for r in rs],
        )

    def fetch(self, url: str) -> Page:
        return self._record(f"fetch|{url}", lambda: self._inner.fetch(url), asdict)

    def search(self, query: str) -> list[str]:
        return self._record(f"search|{query}", lambda: self._inner.search(query), list)


class ReplayWeb:
    def __init__(self, directory: Path):
        self._tape = _Tape(directory / "web.json")

    def _get(self, key: str):
        item = self._tape.get(key)
        if isinstance(item, dict) and "error" in item:
            raise WebError(item["error"]["kind"], item["error"]["message"])
        return item

    def releases(self, seed: str, since: datetime) -> list[Release]:
        return [_release(d) for d in self._get(_releases_key(seed, since))]

    def fetch(self, url: str) -> Page:
        return Page(**self._get(f"fetch|{url}"))

    def search(self, query: str) -> list[str]:
        return self._get(f"search|{query}")
