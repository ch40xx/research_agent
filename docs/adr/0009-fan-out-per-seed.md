# The graph fans out one Researcher per Seed; the Critic rules on each Claim in isolation

Plain code iterates the Watch's Seeds, and a LangGraph Send starts one Researcher per Seed. Each sees only its Seed's Releases plus the links and searches it does itself, within its share of the budget. Each Claim then goes to the Critic alone, with only its Evidence. A Claim not ruled supported goes back to the Researcher that wrote it, for at most 2 revise rounds, then it is dropped. Plain code merges the surviving Claims into the Report.

Multiple agents are used only where context isolation pays off. A local model's small context isn't crowded by other projects' notes, and the Critic can't be swayed by the Researcher's reasoning. One Seed failing doesn't stall the others.

## Considered Options
- One Researcher loop over all Seeds: rejected. The context fills with every project's notes, and one bad Seed stalls the run.
- An LLM supervisor that hands out the Seeds: rejected. It uses an LLM for a step plain code can do, which breaks the deterministic-first rule.

## Consequences
- One extra Discovery branch runs alongside the Seed branches, with web search only and its own small budget (e.g. 3 searches, 8 fetches). Its Claims go through the same Critic and land in a "Found this week" section. Its prompt gets the Seed list, and plain code drops any of its Claims whose Source is in a Seed's repo. It doesn't check when a page was published, which is why the section says "found", not "new". Release-coverage recall can't measure it, so it's judged by the Critic's Verdicts only.
- A Seed with no Releases in the window gets no branch (ADR-0013).
