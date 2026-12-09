# Sources come from seeds, bounded link-following and web search; X only later, via its API

A Watch lists Seeds that plain code fetches. The researcher may then follow links and run web searches inside a per-run budget (max searches, max page fetches), which is also its step limit. A search result is only a candidate until it is fetched, and every Claim must quote a fetched Source, so the critic treats seeded and searched Sources the same. Seeds double as a recall check: changes in seeded release notes must appear in the Report.

## Considered Options
- Seeds only: rejected, it is a pipeline, not an agent, and cannot answer "why does this change matter".
- Open web search only: rejected as the sole path, too noisy and no recall baseline.
- X via a headless browser on a personal account: rejected for good. X's terms ban scraping and browser automation (permanent suspension per its developer docs). X comes after v1 as one more Source type through the official pay-per-use API.

## Consequences
- v1 web search is Tavily, one adapter behind the Source interface. Search returns URLs only and our own fetcher downloads every page, so Evidence is always quoted from the real page, never from a provider's summary. Unit tests replay recorded search responses.
- Recall is release coverage: every release a Seed published in the window must be cited by at least one supported Claim. Plain code checks it (release tags vs Claim citations), with no labels or judgment. Coarse on purpose: hand-picked "notable items" would need weekly subjective labels.
