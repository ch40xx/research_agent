"""Evidence guard (ADR-0012): is a Claim's Evidence in what the Researcher was shown?"""

import re
import unicodedata

from research_agent.ports import Release

EVIDENCE_NOT_FOUND = "evidence not found in source"
SOURCE_NOT_SHOWN = "source not shown in this branch"
TAG_NOT_IN_WINDOW = "release tag not in window"

_QUOTES = str.maketrans({c: "'" for c in "‘’‚‛′"} | {c: '"' for c in "“”„″"})
_DASHES = str.maketrans({c: "-" for c in "–—‒−"})
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_MD_SYMBOLS = re.compile(r"[*_`]")
_LINE_START = re.compile(r"^[#>]+", re.MULTILINE)


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower().translate(_QUOTES).translate(_DASHES)
    text = _LINK.sub(r"\1", text)
    text = _LINE_START.sub("", _MD_SYMBOLS.sub("", text))
    return " ".join(text.split())


def evidence_found(evidence: str, text: str) -> bool:
    # an empty quote would match anywhere, so it is never "found"
    needle = normalise(evidence)
    return bool(needle) and needle in normalise(text)


def url_key(url: str) -> str:
    return url.split("#", 1)[0].rstrip("/")


def guard_reason(
    source_url: str, evidence: str, release_tag: str | None, releases: list[Release]
) -> str | None:
    """Why a Seed Claim fails the guard, or None. `releases` is everything the branch was shown."""
    by_tag = {r.tag: r for r in releases}
    if release_tag not in by_tag:
        return TAG_NOT_IN_WINDOW
    if url_key(source_url) not in {url_key(r.url) for r in releases}:
        return SOURCE_NOT_SHOWN
    if not evidence_found(evidence, by_tag[release_tag].body):
        return EVIDENCE_NOT_FOUND
    return None
