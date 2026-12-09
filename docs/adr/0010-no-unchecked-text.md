# A Report contains no text the Critic hasn't checked

A Report leads with Highlights: three supported Claims, plus a summary of at most two sentences written only from those Claims. An LLM picks the three by returning their Claim IDs, and code copies their stored text, so the LLM never retypes a Claim. The Critic checks the summary against those three Claims as its Evidence. If the summary fails, the Report leaves it out. With fewer than three supported Claims (a quiet week), there are no Highlights. Below them come one section per Seed, "Found this week" from Discovery, and a footer listing dropped Claims with their reasons, failed branches, budget hits, models used and cost.

Amended 2026-12-09 (spec review): Highlights changed from "up to three, quoted word for word by the LLM" to "three, chosen by ID and copied by code". The old wording contradicted the rule that there are no Highlights below three supported Claims, and it left an LLM copy unchecked.

## Considered Options
- An unconstrained written summary: rejected. It would be the only unchecked text, in the most-read spot.
- No summary at all: rejected. The user wants the gist at a glance.
- The LLM quotes the Highlighted Claims itself, with a word-for-word check in code: rejected. Copying by ID makes the check unnecessary.
