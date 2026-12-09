"""The Watch file and the window rule. Pure code: no Topic-specific logic lives in the core."""

import re
import tomllib
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from research_agent.ports import Release

NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")
SEED = re.compile(r"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$")


class Budget(BaseModel):
    model_config = ConfigDict(extra="forbid")

    searches: int = Field(10, ge=0)
    fetches: int = Field(30, ge=0)
    researcher_tokens: int = Field(200_000, ge=0)
    revisions: int = Field(2, ge=0)
    discovery_searches: int = Field(3, ge=0)
    discovery_fetches: int = Field(8, ge=0)

    @model_validator(mode="after")
    def discovery_within_total(self):
        for kind in ("searches", "fetches"):
            if getattr(self, f"discovery_{kind}") > getattr(self, kind):
                raise ValueError(f"discovery_{kind} is larger than {kind}")
        return self


class Watch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    topic: str
    seeds: list[str]
    window_days: int = Field(7, ge=1)
    budget: Budget = Budget()

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        if not NAME.match(v):
            raise ValueError(f"must match {NAME.pattern}")
        return v

    @field_validator("seeds")
    @classmethod
    def _seeds(cls, v: list[str]) -> list[str]:
        for seed in v:
            if not SEED.match(seed):
                raise ValueError(f"{seed!r} must match {SEED.pattern}")
        return v


class WatchFileError(Exception):
    """An invalid Watch file; the message names the bad field."""


def load_watch(path: Path) -> Watch:
    try:
        return Watch.model_validate(tomllib.loads(path.read_text()))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise WatchFileError(f"{path}: {exc}") from exc
    except ValidationError as exc:
        problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        raise WatchFileError(f"{path}: {problems}") from exc


def default_end_date(now: datetime | None = None) -> date:
    """Yesterday in UTC, the last full day."""
    return (now or datetime.now(UTC)).astimezone(UTC).date() - timedelta(days=1)


def window(end_date: date, window_days: int) -> tuple[datetime, datetime]:
    """(start, end): end is 00:00 UTC the day after end_date."""
    end = datetime.combine(end_date + timedelta(days=1), time(), tzinfo=UTC)
    return end - timedelta(days=window_days), end


def in_window(release: Release, start: datetime, end: datetime) -> bool:
    return start < release.published_at <= end and not release.draft and not release.prerelease
