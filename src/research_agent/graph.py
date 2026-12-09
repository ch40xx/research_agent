"""The Watch graph (ADR-0009): one parallel branch per Seed.

top:    START --Send per Seed with Releases--> branch --> END
branch: researcher -> guard -> critic, then back to researcher while a Claim is rejected and
        revisions remain (a compiled subgraph that the top-level `branch` node runs)
"""

import logging
import operator
from dataclasses import replace
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from research_agent.agents import ask_researcher, judge, opening_messages, revision_turn
from research_agent.claims import Check, ClaimRecord, Failure, UsageRecord
from research_agent.guard import guard_reason
from research_agent.ports import LLM, Release, Web

logger = logging.getLogger("research_agent.guard")

# each Claim gets at most this many revisions, so at most 3 checks (spec: Revise loop)
MAX_REVISIONS = 2

# longest legal path of each graph in langgraph steps (every node, plus the input step langgraph
# counts itself); tests pin these against the real graphs
BRANCH_STEPS = 3 * (1 + MAX_REVISIONS) + 1
RUN_STEPS = 2


def recursion_limit_for(steps: int) -> int:
    # headroom, but any accidental loop stops fast
    return steps + 3


BRANCH_RECURSION_LIMIT = recursion_limit_for(BRANCH_STEPS)
RUN_RECURSION_LIMIT = recursion_limit_for(RUN_STEPS)


class RunState(TypedDict, total=False):
    releases: dict[str, list[Release]]
    # branches write these in parallel: a plain key would raise InvalidUpdateError
    claims: Annotated[list[ClaimRecord], operator.add]
    failures: Annotated[list[Failure], operator.add]
    usage: Annotated[list[UsageRecord], operator.add]


class BranchState(TypedDict, total=False):
    branch: str
    releases: list[Release]
    # the Researcher's own conversation; one turn is added per revision round
    messages: list[dict]
    records: list[ClaimRecord]
    # text of every page this branch fetched, keyed by requested and final url_key
    pages: dict[str, str]
    # revisions already asked for; the first draft is round 0
    round: int
    # drafting ended (model error or no usable reply), so no more rounds
    ended: bool
    failures: Annotated[list[Failure], operator.add]
    usage: Annotated[list[UsageRecord], operator.add]


def _reject(r: ClaimRecord, by: str, reason: str, result: str) -> ClaimRecord:
    # "dropped" here is provisional: a revision round can still turn it back into "pending"
    return replace(
        r,
        status="dropped",
        last_reason=reason,
        rejected_by=by,
        checks=[*r.checks, Check(r.version, by, result, reason)],
    )


def build_branch_graph(llm: LLM, web: Web):
    def researcher(state: BranchState) -> dict:
        messages = list(state.get("messages") or opening_messages(state["releases"]))
        records = state.get("records", [])
        revising = "records" in state
        usage: list[UsageRecord] = []
        pages = dict(state.get("pages") or {})
        if revising:
            messages.append(revision_turn([r for r in records if r.status == "dropped"]))
        try:
            drafts = ask_researcher(llm, web, state["branch"], messages, usage, pages)
        except Exception as exc:
            # the branch ends here but keeps what it already holds
            failure = Failure(state["branch"], type(exc).__name__, str(exc))
            return {"records": records, "usage": usage, "failures": [failure], "ended": True}
        out = {
            "messages": messages,
            "pages": pages,
            "usage": usage,
            "round": state.get("round", -1) + 1,
        }
        if drafts is None:
            return out | {"records": records, "ended": True}
        if not revising:
            new = [
                ClaimRecord(
                    id=f"{state['branch']}-{i}",
                    branch=state["branch"],
                    version=1,
                    text=d.text,
                    source_url=d.source_url,
                    evidence=d.evidence,
                    release_tag=d.release_tag,
                )
                for i, d in enumerate(drafts, 1)
            ]
            return out | {"records": new}
        # shortcut: a draft with an unknown or null id in a revision round is ignored; revisit
        # when ticket 04 lets the Researcher find new Claims while revising
        by_id = {d.id: d for d in drafts if d.id}
        revised = []
        for r in records:
            d = by_id.get(r.id)
            if r.status != "dropped":
                revised.append(r)
            elif d is None:
                revised.append(replace(r, status="withdrawn"))
            else:
                revised.append(
                    replace(
                        r,
                        version=r.version + 1,
                        text=d.text,
                        source_url=d.source_url,
                        evidence=d.evidence,
                        release_tag=d.release_tag,
                        status="pending",
                    )
                )
        return out | {"records": revised}

    def guard(state: BranchState) -> dict:
        records = []
        checked = rejected = 0
        for r in state["records"]:
            if r.status != "pending":
                records.append(r)
                continue
            checked += 1
            reason = guard_reason(
                r.source_url, r.evidence, r.release_tag, state["releases"], state.get("pages")
            )
            if reason is None:
                records.append(r)
            else:
                rejected += 1
                records.append(_reject(r, "guard", reason, "unsupported"))
        # one logger per branch, so the line reads `research_agent.guard.<branch> guard_rejected=..`
        logging.getLogger(f"{logger.name}.{state['branch']}").info(
            "guard_rejected=%d of %d", rejected, checked
        )
        return {"records": records}

    def critic(state: BranchState) -> dict:
        records, usage = [], []
        for r in state["records"]:
            if r.status != "pending":
                records.append(r)
                continue
            verdict, used = judge(llm, r)
            if used:
                usage.append(used)
            if verdict.verdict == "supported":
                check = Check(r.version, "critic", "supported", verdict.reason)
                records.append(
                    replace(
                        r,
                        status="supported",
                        last_reason=None,
                        rejected_by=None,
                        checks=[*r.checks, check],
                    )
                )
            else:
                records.append(_reject(r, "critic", verdict.reason, verdict.verdict))
        return {"records": records, "usage": usage}

    def revise_or_end(state: BranchState) -> str:
        if state.get("ended") or state["round"] >= MAX_REVISIONS:
            return END
        return "researcher" if any(r.status == "dropped" for r in state["records"]) else END

    g = StateGraph(BranchState)
    g.add_node("researcher", researcher)
    g.add_node("guard", guard)
    g.add_node("critic", critic)
    g.add_edge(START, "researcher")
    g.add_edge("researcher", "guard")
    g.add_edge("guard", "critic")
    g.add_conditional_edges("critic", revise_or_end, ["researcher", END])
    return g.compile()


def build_graph(llm: LLM, web: Web):
    branch_graph = build_branch_graph(llm, web)

    def fan_out(state: RunState) -> list[Send]:
        return [
            Send("branch", {"branch": seed, "releases": rels})
            for seed, rels in state["releases"].items()
            if rels
        ]

    def branch(state: BranchState) -> dict:
        # stream, not invoke: when the branch raises, the last state still holds its Claims
        last: dict = {}
        try:
            for step in branch_graph.stream(
                {"branch": state["branch"], "releases": state["releases"]},
                {"recursion_limit": BRANCH_RECURSION_LIMIT},
                stream_mode="values",
            ):
                last = step
        except Exception as exc:
            # a superstep is transactional: one raising branch would drop every sibling's
            # update, so it returns a Failure and what it already had supported instead
            return {
                "claims": [r for r in last.get("records", []) if r.status == "supported"],
                "failures": [Failure(state["branch"], type(exc).__name__, str(exc))],
                "usage": last.get("usage", []),
            }
        return {
            "claims": last["records"],
            "failures": last.get("failures", []),
            "usage": last.get("usage", []),
        }

    g = StateGraph(RunState)
    g.add_node("branch", branch)
    g.add_conditional_edges(START, fan_out, ["branch"])
    g.add_edge("branch", END)
    return g.compile()
