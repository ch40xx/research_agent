"""Markdown Report, rendered by plain code."""

from datetime import date

from research_agent.claims import DISCOVERY, BudgetHit, ClaimRecord, Failure, UsageRecord
from research_agent.ports import Release


def _cost_lines(usage: list[UsageRecord]) -> list[str]:
    if not usage:
        return ["- no model calls"]
    lines = []
    for role in ("researcher", "critic"):
        for model in dict.fromkeys(u.model for u in usage if u.role == role):
            rows = [u for u in usage if u.role == role and u.model == model]
            costs = [u.est_cost_usd for u in rows]
            cost = "n/a" if None in costs else f"${sum(costs):.4f}"
            tokens = (
                f"{sum(u.input_tokens for u in rows)} in / {sum(u.output_tokens for u in rows)} out"
            )
            lines.append(f"- {role}: {model}, {tokens}, {cost}")
    return lines


def render_report(
    name: str,
    end_date: date,
    releases: dict[str, list[Release]],
    claims: list[ClaimRecord],
    uncovered: list[tuple[str, str]],
    usage: list[UsageRecord],
    failures: list[Failure],
    budget_hits: list[BudgetHit],
    unfetched: set[str],
    highlights: list[ClaimRecord],
    summary: str | None,
) -> str:
    """`releases` maps each Seed, in Watch-file order, to its Releases in the window.

    `unfetched` holds the Seeds whose Releases could not be fetched. A Seed whose branch failed
    renders like any other with no supported Claims: its tags, then the footer names the failure.

    `highlights` are the three Claims copied by code; `summary` is None unless it passed.

    Only supported Claims render, each under the tag of the Release it names.
    """
    supported = [c for c in claims if c.status == "supported"]
    lines = [f"# {name}: week ending {end_date.isoformat()}", ""]
    if highlights:
        lines += [
            "## Highlights",
            *(f"- {c.text} ([source]({c.source_url}))" for c in highlights),
            "",
        ]
        if summary:
            lines += [summary, ""]
    for seed, rels in releases.items():
        lines.append(f"## {seed}")
        if seed in unfetched:
            lines += ["Releases could not be fetched (see Failed).", ""]
        elif not rels:
            lines += ["No Releases this week.", ""]
        for r in rels:
            lines.append(f"### {r.tag}")
            lines += [
                f"- {c.text} ([source]({c.source_url}))"
                for c in supported
                if c.branch == seed and c.release_tag == r.tag
            ]
            lines.append("")
    found = [c for c in supported if c.branch == DISCOVERY]
    lines += ["## Found this week"]
    lines += [f"- {c.text} ([source]({c.source_url}))" for c in found] or ["Nothing found."]
    lines += ["", "---"]
    gone = [c for c in claims if c.status in ("dropped", "withdrawn")]
    if gone:
        lines.append("### Dropped")
        for c in gone:
            who = c.rejected_by if c.status == "dropped" else "withdrawn"
            lines.append(f"- {c.text}: {c.last_reason} ({who})")
    if failures:
        lines += ["### Failed", *(f"- {f.branch}: {f.kind}" for f in failures)]
    if budget_hits:
        lines += ["### Budget hit", *(f"- {h.branch}: {h.limit}" for h in budget_hits)]
    if uncovered:
        lines += ["### Uncovered Releases", *(f"- {seed} {tag}" for seed, tag in uncovered)]
    lines += ["### Cost", *_cost_lines(usage), ""]
    return "\n".join(lines)
