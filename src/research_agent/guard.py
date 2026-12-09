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
    source_url: str,
    evidence: str,
    release_tag: str | None,
    releases: list[Release],
    pages: dict[str, str] | None = None,
) -> str | None:
    """Why a Seed Claim fails the guard, or None.

    `releases` is everything the branch was shown; `pages` maps url_key(requested or final URL)
    to the text of each page this branch fetched.
    """
    by_tag = {r.tag: r for r in releases}
    if release_tag not in by_tag:
        return TAG_NOT_IN_WINDOW
    key = url_key(source_url)
    if key in {url_key(r.url) for r in releases}:
        shown = by_tag[release_tag].body
    elif pages and key in pages:
        shown = pages[key]
    else:
        return SOURCE_NOT_SHOWN
    return None if evidence_found(evidence, shown) else EVIDENCE_NOT_FOUND
