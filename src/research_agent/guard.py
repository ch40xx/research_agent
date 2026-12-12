"""Evidence guard (ADR-0012): is a Claim's Evidence in what the Researcher was shown?"""

import re
import unicodedata

from research_agent.ports import Release

EVIDENCE_NOT_FOUND = "evidence not found in source"
SOURCE_NOT_SHOWN = "source not shown in this branch"
TAG_NOT_IN_WINDOW = "release tag not in window"
NUMBERS_NOT_IN_EVIDENCE = "numbers not in evidence"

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


# a comma between digits is a thousands separator; keep `1,000` and `1000` the same number
_DIGIT_COMMA = re.compile(r"(?<=\d),(?=\d)")
# maximal runs, so `1.8` is never found inside `1.8.3` and a trailing `.` is left out
_NUMBER = re.compile(r"\d+(?:\.\d+)*")


def _numbers(text: str) -> list[str]:
    return _NUMBER.findall(_DIGIT_COMMA.sub("", normalise(text)))


# shortcut: numbers written as words ("three") are not checked,
# add a word map if live runs show them
def missing_numbers(claim: str, evidence: str, release: str = "") -> list[str]:
    """Numbers written in digits in the Claim that the Evidence doesn't state (ADR-0022).

    `release` is the matched Release's tag and title; its numbers count as stated (ADR-0023).
    """
    stated = set(_numbers(evidence)) | set(_numbers(release))
    return list(dict.fromkeys(n for n in _numbers(claim) if n not in stated))


def url_key(url: str) -> str:
    return url.split("#", 1)[0].rstrip("/")


def in_seed_repo(url: str, seeds: list[str]) -> bool:
    """True when the URL is a Seed's repo page or below it, ignoring case (ticket 09)."""
    # shortcut: `?` and `#` right after the repo name don't count as the end, so
    # `github.com/o/r?tab=x` slips through; add them if that shows up in a real run
    low = url.lower()
    return any(
        low == (base := f"https://github.com/{seed.lower()}") or low.startswith(base + "/")
        for seed in seeds
    )


def match_release(release_tag: str | None, releases: list[Release]) -> Release | None:
    """The Release a Claim names: by tag, else by a title no other Release shares (ticket 14)."""
    for r in releases:
        if r.tag == release_tag:
            return r
    # an empty title is no name, and a shared title can't say which Release was meant
    titled = [r for r in releases if r.name and r.name == release_tag]
    return titled[0] if len(titled) == 1 else None


def own_release_text(source_url: str, release_tag: str | None, releases: list[Release]) -> str:
    """Tag and title of the Release the Claim's Evidence was checked against, else "" (ADR-0023).

    Only a Claim sourced from a Release page has one; Discovery and other pages get nothing.
    """
    matched = match_release(release_tag, releases)
    if matched is None or url_key(source_url) not in {url_key(r.url) for r in releases}:
        return ""
    return f"{matched.tag} {matched.name}"


def guard_reason(
    source_url: str,
    evidence: str,
    release_tag: str | None,
    releases: list[Release],
    pages: dict[str, str] | None = None,
    discovery: bool = False,
) -> str | None:
    """Why a Claim fails the guard, or None.

    `releases` is everything the branch was shown; `pages` maps url_key(requested or final URL)
    to the text of each page this branch fetched. A Discovery Claim has no Release, so the tag
    check is skipped and only its page is checked.
    """
    key = url_key(source_url)
    if discovery:
        shown = (pages or {}).get(key)
    else:
        matched = match_release(release_tag, releases)
        if matched is None:
            return TAG_NOT_IN_WINDOW
        if key in {url_key(r.url) for r in releases}:
            shown = matched.body
        else:
            shown = (pages or {}).get(key)
    if shown is None:
        return SOURCE_NOT_SHOWN
    return None if evidence_found(evidence, shown) else EVIDENCE_NOT_FOUND
