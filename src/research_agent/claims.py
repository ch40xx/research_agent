"""Claim shapes: what the Researcher submits, what the Critic returns, what a run records."""

from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ConfigDict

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
