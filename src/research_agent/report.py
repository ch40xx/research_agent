"""Markdown Report, rendered by plain code. Claim sections arrive with ticket 02b."""

from datetime import date

from research_agent.ports import Release


def render_report(name: str, end_date: date, releases: dict[str, list[Release]]) -> str:
    """`releases` maps each Seed, in Watch-file order, to its Releases in the window."""
    lines = [f"# {name}: week ending {end_date.isoformat()}", ""]
    for seed, rels in releases.items():
        lines.append(f"## {seed}")
        if rels:
            lines += [line for r in rels for line in (f"### {r.tag}", "")]
        else:
            lines += ["No Releases this week.", ""]
    lines += ["## Found this week", "Nothing found.", "", "---"]
    uncovered = [f"- {seed} {r.tag}" for seed, rels in releases.items() for r in rels]
    if uncovered:
        lines += ["### Uncovered Releases", *uncovered]
    lines += ["### Cost", "- no model calls", ""]
    return "\n".join(lines)
