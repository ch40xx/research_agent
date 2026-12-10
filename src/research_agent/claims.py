"""Claim shapes: what the Researcher submits, what the Critic returns, what a run records."""

import re
from dataclasses import dataclass, field
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

from research_agent.guard import normalise

# the branch name of the Discovery branch; Seed branches are named owner/repo
DISCOVERY = "discovery"

Result = Literal["supported", "partly_supported", "unsupported"]


class ClaimDraft(BaseModel):
    id: str | None = None
    text: str
    source_url: str
    evidence: str
    release_tag: str | None = None


class SubmitClaims(BaseModel):
    claims: list[ClaimDraft]


class Verdict(BaseModel):
    # forbid emits additionalProperties: false, which strict json_schema mode requires
    model_config = ConfigDict(extra="forbid")

    verdict: Result
    reason: str


class MarkedDetail(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # whitespace-only must fail too, so strip before the length check
    detail: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    stated: bool


class CriticReply(BaseModel):
    model_config = ConfigDict(extra="forbid")

    details: list[MarkedDetail]


_DIGIT_COMMA = re.compile(r"(?<=\d),(?=\d)")
_TOKEN = re.compile(r"\d+(?:\.\d+)*")


def _tokens(text: str) -> list[str]:
    return _TOKEN.findall(_DIGIT_COMMA.sub("", normalise(text)))


def _join(details: list[MarkedDetail]) -> str:
    return "; ".join(" ".join(d.detail.split()) for d in details)


def verdict_from(details: list[MarkedDetail], claim: str) -> Verdict:
    """The Verdict rule: the Critic marks Details, this fixed rule rules (ADR-0019)."""
    if not details:
        return Verdict(verdict="unsupported", reason="critic returned no Details")
    # the model can't be trusted to notice a version or number it never checked
    covered = {t for d in details for t in _tokens(d.detail)}
    uncovered = list(dict.fromkeys(t for t in _tokens(claim) if t not in covered))
    if all(d.stated for d in details) and not uncovered:
        return Verdict(
            verdict="supported", reason=f"every Detail stated in Evidence: {_join(details)}"
        )
    unstated = [d for d in details if not d.stated]
    parts = []
    if unstated:
        parts.append(f"not stated in Evidence: {_join(unstated)}")
    if uncovered:
        parts.append(f"not checked: {'; '.join(uncovered)}")
    return Verdict(
        verdict="partly_supported" if len(unstated) < len(details) else "unsupported",
        reason=" | ".join(parts),
    )


@dataclass
class Check:
    version: int
    by: Literal["guard", "critic"]
    result: Result
    reason: str


@dataclass
class Draft:
    version: int
    text: str
    source_url: str
    evidence: str
    release_tag: str | None


@dataclass
class ClaimRecord:
    id: str
    branch: str
    version: int
    text: str
    source_url: str
    evidence: str
    release_tag: str | None
    # "pending" only lives inside a branch; every record leaves it supported or dropped
    status: Literal["pending", "supported", "dropped", "withdrawn", "filtered"] = "pending"
    last_reason: str | None = None
    rejected_by: Literal["guard", "critic"] | None = None
    checks: list[Check] = field(default_factory=list)
    # superseded drafts, oldest first; the record itself holds the latest, so the store and the
    # labelling export can reach the first version
    earlier: list[Draft] = field(default_factory=list)


@dataclass
class Failure:
    branch: str
    kind: str
    message: str


@dataclass
class UsageRecord:
    branch: str
    role: str
    model: str
    input_tokens: int
    output_tokens: int
    est_cost_usd: float | None


@dataclass
class BudgetHit:
    branch: str
    limit: Literal["searches", "fetches", "researcher_tokens"]
