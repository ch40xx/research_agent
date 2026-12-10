"""Real Web port: GitHub Releases, page fetch (public hosts only) and Tavily search."""

import ipaddress
import os
import re
import socket
import time
from collections.abc import Callable
from datetime import datetime
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin, urlsplit

import httpx

from research_agent.ports import Page, Release, WebError
from research_agent.text import clean_body

API = "https://api.github.com"
_NEXT_LINK = re.compile(r'<([^>]+)>;\s*rel="next"')
_MAX_ATTEMPTS = 5
# a cron run must not sleep for an hour on a rate limit; after the capped wait the retry
# fails and surfaces as a WebError
MAX_WAIT_S = 60.0

TAVILY_URL = "https://api.tavily.com/search"
SEARCH_MAX_RESULTS = 5
MAX_REDIRECTS = 3
# shortcut: placeholder until the first live run with fetch picks a real size
DEFAULT_FETCH_MAX_CHARS = 12000
_REDIRECT_CODES = {301, 302, 303, 307, 308}
_SKIPPED_TAGS = {"script", "style", "noscript", "template"}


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


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: Any) -> None:
        if tag in _SKIPPED_TAGS:
            self._skip += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIPPED_TAGS and self._skip:
            self._skip -= 1

    def handle_data(self, data: str) -> None:
        if not self._skip and data.strip():
            self.parts.append(data.strip())


def html_to_text(html: str) -> str:
    parser = _TextExtractor()
    parser.feed(html)
    parser.close()
    return "\n".join(parser.parts)


def resolve_host(host: str) -> list[str]:
    return [info[4][0] for info in socket.getaddrinfo(host, None)]


def check_public(url: str, resolve: Callable[[str], list[str]]) -> None:
    """Refuse anything but an http(s) URL whose host resolves only to global addresses."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise WebError("BadUrl", f"only http(s) URLs are fetched: {url}")
    try:
        addresses = resolve(parts.hostname)
    except OSError as exc:
        raise WebError("ResolveError", f"{parts.hostname}: {exc}") from exc
    if not addresses:
        raise WebError("ResolveError", f"{parts.hostname} did not resolve")
    for raw in addresses:
        addr = ipaddress.ip_address(raw.split("%")[0])
        # an IPv4-mapped IPv6 address must be judged as the IPv4 address it wraps
        if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped:
            addr = addr.ipv4_mapped
        if not addr.is_global:
            raise WebError("PrivateAddress", f"{parts.hostname} resolves to non-public {addr}")


class GitHubWeb:
    def __init__(
        self,
        token: str | None = None,
        *,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.time,
        resolve: Callable[[str], list[str]] = resolve_host,
        fetch_max_chars: int | None = None,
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
        self._resolve = resolve
        self._fetch_max_chars = fetch_max_chars or int(
            os.getenv("FETCH_MAX_CHARS", DEFAULT_FETCH_MAX_CHARS)
        )
        # separate from the GitHub client so no default header (the token) can reach other hosts;
        # redirects are followed by hand so every hop is checked
        self._pages = httpx.Client(timeout=30, transport=transport, follow_redirects=False)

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
                            name=raw.get("name") or "",
                        )
                    )
                next_url = next_link(resp.headers.get("link"))
                # the next link already carries the query string
                params = None
        except httpx.HTTPError as exc:
            raise WebError(type(exc).__name__, f"{seed}: {exc}") from exc
        return found

    def fetch(self, url: str) -> Page:
        current = url
        try:
            for _ in range(MAX_REDIRECTS + 1):
                # shortcut: DNS can change between this check and the connection (rebinding);
                # fine for a local CLI, pin the resolved address if this ever runs as a service
                check_public(current, self._resolve)
                # shortcut: the body is read whole, so a huge page costs memory; stream with a
                # byte cap if that bites
                resp = self._pages.get(current)
                if resp.status_code not in _REDIRECT_CODES:
                    break
                location = resp.headers.get("location")
                if not location:
                    raise WebError("BadRedirect", f"{current} redirected without a location")
                current = urljoin(current, location)
            else:
                raise WebError("TooManyRedirects", f"more than {MAX_REDIRECTS} redirects: {url}")
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            raise WebError(type(exc).__name__, f"{url}: {exc}") from exc
        kind = resp.headers.get("content-type", "").lower()
        if "html" in kind:
            text = html_to_text(resp.text)
        elif kind.startswith("text/") or "json" in kind:
            text = resp.text
        else:
            raise WebError("UnsupportedContent", f"{current} is {kind or 'of unknown type'}")
        return Page(url, current, clean_body(text, self._fetch_max_chars))

    def search(self, query: str) -> list[str]:
        key = os.getenv("TAVILY_API_KEY")
        if not key:
            raise WebError("NoApiKey", "TAVILY_API_KEY is not set")
        try:
            resp = self._pages.post(
                TAVILY_URL,
                headers={"Authorization": f"Bearer {key}"},
                json={"query": query, "max_results": SEARCH_MAX_RESULTS},
            )
            resp.raise_for_status()
            return [r["url"] for r in resp.json()["results"]][:SEARCH_MAX_RESULTS]
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            raise WebError(type(exc).__name__, f"search {query!r}: {exc}") from exc
