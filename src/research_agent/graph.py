"""The Watch graph (ADR-0009): one parallel branch per Seed.

top:    START --Send per Seed with Releases--> branch --> END
branch: researcher -> guard -> critic   (a compiled subgraph that the top-level `branch` node runs)
"""

import logging
import operator
from dataclasses import replace
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from research_agent.agents import draft_claims, judge
from research_agent.claims import Check, ClaimRecord, Failure, UsageRecord
from research_agent.guard import guard_reason
from research_agent.ports import LLM, Release

logger = logging.getLogger("research_agent.guard")

# longest legal path of each graph in langgraph steps (every node, plus the input step langgraph
# counts itself); tests pin these against the real graphs
BRANCH_STEPS = 4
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
    records: list[ClaimRecord]
    failures: Annotated[list[Failure], operator.add]
    usage: Annotated[list[UsageRecord], operator.add]


def build_branch_graph(llm: LLM):
    def researcher(state: BranchState) -> dict:
        records: list[ClaimRecord] = []
        usage: list[UsageRecord] = []
        failures: list[Failure] = []
        try:
            draft_claims(llm, state["branch"], state["releases"], records, usage)
        except Exception as exc:
            # the branch ends here but keeps what it already holds
            failures.append(Failure(state["branch"], type(exc).__name__, str(exc)))
        return {"records": records, "usage": usage, "failures": failures}

    def guard(state: BranchState) -> dict:
        records = []
        rejected = 0
        for r in state["records"]:
            reason = guard_reason(r.source_url, r.evidence, r.release_tag, state["releases"])
            if reason is None:
                records.append(r)
                continue
            rejected += 1
            check = Check(r.version, "guard", "unsupported", reason)
            records.append(
                replace(
                    r, status="dropped", last_reason=reason, rejected_by="guard", checks=[check]
                )
            )
        # one logger per branch, so the line reads `research_agent.guard.<branch> guard_rejected=..`
        logging.getLogger(f"{logger.name}.{state['branch']}").info(
            "guard_rejected=%d of %d", rejected, len(records)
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
            check = Check(r.version, "critic", verdict.verdict, verdict.reason)
            if verdict.verdict == "supported":
                records.append(replace(r, status="supported", checks=[check]))
            else:
                records.append(
                    replace(
                        r,
                        status="dropped",
                        last_reason=verdict.reason,
                        rejected_by="critic",
                        checks=[check],
                    )
                )
        return {"records": records, "usage": usage}

    g = StateGraph(BranchState)
    g.add_node("researcher", researcher)
    g.add_node("guard", guard)
    g.add_node("critic", critic)
    g.add_edge(START, "researcher")
    g.add_edge("researcher", "guard")
    g.add_edge("guard", "critic")
    g.add_edge("critic", END)
    return g.compile()


def build_graph(llm: LLM):
    branch_graph = build_branch_graph(llm)

    def fan_out(state: RunState) -> list[Send]:
        return [
            Send("branch", {"branch": seed, "releases": rels})
            for seed, rels in state["releases"].items()
            if rels
        ]

    def branch(state: BranchState) -> dict:
        try:
            out = branch_graph.invoke(
                {"branch": state["branch"], "releases": state["releases"]},
                {"recursion_limit": BRANCH_RECURSION_LIMIT},
            )
        except Exception as exc:
            # one branch failing, step limit included, must not stall the others
            return {"failures": [Failure(state["branch"], type(exc).__name__, str(exc))]}
        return {
            "claims": out["records"],
            "failures": out.get("failures", []),
            "usage": out.get("usage", []),
        }

    g = StateGraph(RunState)
    g.add_node("branch", branch)
    g.add_conditional_edges(START, fan_out, ["branch"])
    g.add_edge("branch", END)
    return g.compile()
