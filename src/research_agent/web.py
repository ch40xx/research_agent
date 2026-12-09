"""Real Web port. Releases only for now: fetch and search arrive with ticket 04."""

import os
import re
import time
from collections.abc import Callable
from datetime import datetime
from typing import Any

import httpx

from research_agent.ports import Page, Release, WebError

API = "https://api.github.com"
_NEXT_LINK = re.compile(r'<([^>]+)>;\s*rel="next"')
_MAX_ATTEMPTS = 5
# a cron run must not sleep for an hour on a rate limit; after the capped wait the retry
# fails and surfaces as a WebError
MAX_WAIT_S = 60.0


def next_link(link_header: str | None) -> str | None:
    match = _NEXT_LINK.search(link_header or "")
    return match.group(1) if match else None


def rate_limit_wait(resp: httpx.Response, now: float) -> float | None:
    """Seconds to wait before retrying, or None if the response shouldn't be retried."""
    if resp.status_code in (403, 429):
        if "retry-after" in resp.headers:
            return float(resp.headers["retry-after"])
        if resp.headers.get("x-ratelimit-remaining") == "0":
            reset = float(resp.headers.get("x-ratelimit-reset", now + 60))
            return max(reset - now, 0) + 1
        # a 403 without rate-limit headers is a real permission error
        return None
    if resp.status_code >= 500:
        return 5.0
    return None


def _parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value)  # GitHub sends "2024-01-02T03:04:05Z"; 3.11+ accepts Z


class GitHubWeb:
    def __init__(
        self,
        token: str | None = None,
        *,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.time,
    ) -> None:
        token = token or os.getenv("GITHUB_TOKEN")
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        # the token is a default header of this client, so every request must stay on the API
        self._http = httpx.Client(base_url=API, headers=headers, timeout=30, transport=transport)
        self._sleep = sleep
        self._clock = clock

    def _get(self, url: str, params: dict[str, Any] | None) -> httpx.Response:
        for _ in range(_MAX_ATTEMPTS):
            resp = self._http.get(url, params=params)
            wait = rate_limit_wait(resp, self._clock())
            if wait is None:
                break
            self._sleep(min(wait, MAX_WAIT_S))
        resp.raise_for_status()
        return resp

    def releases(self, seed: str, since: datetime) -> list[Release]:
        found: list[Release] = []
        next_url: str | None = f"/repos/{seed}/releases"
        params: dict[str, Any] | None = {"per_page": 100}
        try:
            while next_url:
                if next_url.startswith("http") and not next_url.startswith(API + "/"):
                    raise WebError("ForeignLink", f"{seed}: refusing to follow {next_url}")
                resp = self._get(next_url, params)
                for raw in resp.json():
                    # drafts have no published_at
                    published = _parse_time(raw["published_at"] or raw["created_at"])
                    # shortcut: the list endpoint's order is undocumented (only `latest` is
                    # documented as created_at-desc, the commit date), so a Release published
                    # late from an old commit could sit past this stop; upgrade if one is missed
                    if published <= since:
                        return found
                    found.append(
                        Release(
                            tag=raw["tag_name"],
                            url=raw["html_url"],
                            published_at=published,
                            body=raw["body"] or "",
                            draft=raw["draft"],
                            prerelease=raw["prerelease"],
                        )
                    )
                next_url = next_link(resp.headers.get("link"))
                # the next link already carries the query string
                params = None
        except httpx.HTTPError as exc:
            raise WebError(type(exc).__name__, f"{seed}: {exc}") from exc
        return found

    def fetch(self, url: str) -> Page:
        raise NotImplementedError("fetch arrives with ticket 04")

    def search(self, query: str) -> list[str]:
        raise NotImplementedError("search arrives with ticket 04")
