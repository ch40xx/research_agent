"""The Watch graph (ADR-0009): one parallel branch per Seed, plus one Discovery branch.

top:    START --Send per Seed with Releases, and one for Discovery--> branch --> END
branch: researcher -> guard -> critic, then back to researcher while a Claim is rejected and
        revisions remain (a compiled subgraph that the top-level `branch` node runs)
"""

import logging
import operator
from collections import Counter
from dataclasses import replace
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from research_agent.agents import (
    ask_researcher,
    discovery_messages,
    judge,
    opening_messages,
    revision_turn,
)
from research_agent.claims import (
    DISCOVERY,
    BudgetHit,
    Check,
    ClaimRecord,
    Draft,
    Failure,
    UsageRecord,
)
from research_agent.guard import (
    NUMBERS_NOT_IN_EVIDENCE,
    guard_reason,
    in_seed_repo,
    match_release,
    missing_numbers,
    own_release_text,
)
from research_agent.ports import LLM, Release, Web
from research_agent.watch import Budget, Share, split_budget

logger = logging.getLogger("research_agent.guard")

# default revisions per Claim, so at most 3 checks (spec: Revise loop); the Watch's budget overrides
MAX_REVISIONS = 2


# longest legal path of each graph in langgraph steps (every node, plus the input step langgraph
# counts itself); tests pin these against the real graphs
def branch_steps(revisions: int) -> int:
    return 3 * (1 + revisions) + 1


BRANCH_STEPS = branch_steps(MAX_REVISIONS)
RUN_STEPS = 2


def recursion_limit_for(steps: int) -> int:
    # headroom, but any accidental loop stops fast
    return steps + 3


def branch_recursion_limit(revisions: int) -> int:
    return recursion_limit_for(branch_steps(revisions))


RUN_RECURSION_LIMIT = recursion_limit_for(RUN_STEPS)


class RunState(TypedDict, total=False):
    releases: dict[str, list[Release]]
    topic: str
    seeds: list[str]
    # branches write these in parallel: a plain key would raise InvalidUpdateError
    claims: Annotated[list[ClaimRecord], operator.add]
    failures: Annotated[list[Failure], operator.add]
    usage: Annotated[list[UsageRecord], operator.add]
    budget_hits: Annotated[list[BudgetHit], operator.add]


BRANCH_INPUT = ("branch", "releases", "share", "topic", "seeds")


class BranchState(TypedDict, total=False):
    branch: str
    # empty for Discovery
    releases: list[Release]
    share: Share
    # Discovery only: what it searches, and the tracked repos it must leave out
    topic: str
    seeds: list[str]
    # searches, fetches and Researcher tokens used so far
    spent: Counter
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
    budget_hits: list[BudgetHit]


def _reject(r: ClaimRecord, by: str, reason: str, result: str) -> ClaimRecord:
    # "dropped" here is provisional: a revision round can still turn it back into "pending"
    return replace(
        r,
        status="dropped",
        last_reason=reason,
        rejected_by=by,
        checks=[*r.checks, Check(r.version, by, result, reason)],
    )


def build_branch_graph(llm: LLM, web: Web, revisions: int = MAX_REVISIONS):
    def researcher(state: BranchState) -> dict:
        opening = (
            discovery_messages(state["topic"], state["seeds"])
            if state["branch"] == DISCOVERY
            else opening_messages(state["releases"])
        )
        messages = list(state.get("messages") or opening)
        records = state.get("records", [])
        revising = "records" in state
        usage: list[UsageRecord] = []
        pages = dict(state.get("pages") or {})
        spent = Counter(state.get("spent"))
        hits = list(state.get("budget_hits", []))
        if revising:
            messages.append(
                revision_turn(
                    [r for r in records if r.status == "dropped"], state.get("releases", ())
                )
            )
        try:
            drafts = ask_researcher(
                llm, web, state["branch"], messages, usage, pages, state["share"], spent, hits
            )
        except Exception as exc:
            # the branch ends here but keeps what it already holds
            failure = Failure(state["branch"], type(exc).__name__, str(exc))
            return {
                "records": records,
                "usage": usage,
                "budget_hits": hits,
                "failures": [failure],
                "ended": True,
            }
        out = {
            "messages": messages,
            "pages": pages,
            "usage": usage,
            "spent": spent,
            "budget_hits": hits,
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
                        earlier=[
                            *r.earlier,
                            Draft(r.version, r.text, r.source_url, r.evidence, r.release_tag),
                        ],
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
        checked = rejected = filtered = 0
        discovery = state["branch"] == DISCOVERY
        for r in state["records"]:
            if r.status != "pending":
                records.append(r)
                continue
            # a Seed's repo is already covered by its own branch; no check, no Critic call
            if discovery and in_seed_repo(r.source_url, state["seeds"]):
                filtered += 1
                records.append(replace(r, status="filtered"))
                continue
            checked += 1
            reason = guard_reason(
                r.source_url,
                r.evidence,
                r.release_tag,
                state["releases"],
                state.get("pages"),
                discovery,
            )
            # after the other checks, so each rejection carries one reason and theirs come first
            own = (
                ""
                if discovery
                else own_release_text(r.source_url, r.release_tag, state["releases"])
            )
            if reason is None and (missing := missing_numbers(r.text, r.evidence, own)):
                reason = f"{NUMBERS_NOT_IN_EVIDENCE}: {', '.join(missing)}"
            if reason is None:
                # a Claim that named its Release by title is stored under the real tag
                matched = None if discovery else match_release(r.release_tag, state["releases"])
                records.append(replace(r, release_tag=matched.tag) if matched else r)
            else:
                rejected += 1
                records.append(_reject(r, "guard", reason, "unsupported"))
        # one logger per branch, so the line reads `research_agent.guard.<branch> guard_rejected=..`
        logging.getLogger(f"{logger.name}.{state['branch']}").info(
            "guard_rejected=%d of %d", rejected, checked
        )
        if filtered:
            logging.getLogger(f"{logger.name}.{state['branch']}").info("filtered=%d", filtered)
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
        if state.get("ended") or state["round"] >= revisions:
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


def build_graph(llm: LLM, web: Web, budget: Budget):
    branch_graph = build_branch_graph(llm, web, budget.revisions)

    def fan_out(state: RunState) -> list[Send]:
        with_releases = [seed for seed, rels in state["releases"].items() if rels]
        shares = split_budget(budget, with_releases)
        seed_sends = [
            Send(
                "branch",
                {"branch": seed, "releases": state["releases"][seed], "share": shares[seed]},
            )
            for seed in with_releases
        ]
        discovery = Send(
            "branch",
            {
                "branch": DISCOVERY,
                "releases": [],
                "share": shares[DISCOVERY],
                "topic": state["topic"],
                "seeds": state["seeds"],
            },
        )
        return [*seed_sends, discovery]

    def branch(state: BranchState) -> dict:
        # stream, not invoke: when the branch raises, the last state still holds its Claims
        last: dict = {}
        try:
            for step in branch_graph.stream(
                {
                    k: state[k]
                    for k in ("branch", "releases", "share", "topic", "seeds")
                    if k in state
                },
                {"recursion_limit": branch_recursion_limit(budget.revisions)},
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
                "budget_hits": last.get("budget_hits", []),
            }
        return {
            "claims": last["records"],
            "failures": last.get("failures", []),
            "usage": last.get("usage", []),
            "budget_hits": last.get("budget_hits", []),
        }

    g = StateGraph(RunState)
    g.add_node("branch", branch)
    g.add_conditional_edges(START, fan_out, ["branch"])
    g.add_edge("branch", END)
    return g.compile()
