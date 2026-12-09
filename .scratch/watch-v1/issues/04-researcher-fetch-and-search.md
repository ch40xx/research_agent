# 04: Researcher tools: fetch pages and search the web

**What to build:** The Researcher becomes a tool-using agent. It follows links from the Release notes (PRs, docs, blog posts) and runs web searches, so the Report can say why a change matters. Every linked page it cites is one it fetched itself in this branch. Spec: Ports > Web port, Graph > Researcher, Guard and Failure; Interfaces > Ports, Model replies, Guard matching. Stories 9–11, 16. ADR-0002, ADR-0012.

**Blocked by:** 03.

**Status:** ready-for-agent

- [ ] The Researcher gets the tools `fetch(url)` and `search(query)` alongside `submit_claims`. A `WebError` comes back to it as a tool error, and the branch carries on.
- [ ] Temporary stop condition: a branch's tool loop ends after 20 tool calls. Mark it with `shortcut:`; ticket 06's budget replaces it.
- [ ] Fetch, in the real Web port:
  - HTML becomes text with stdlib `html.parser`. The text is cut with Project 1's `clean_body` (`/home/ch40xx/Projects/triage_agent/src/triage_agent/text.py`) to `FETCH_MAX_CHARS`. The default is 12000, a `shortcut:` placeholder until the first live run with fetch.
  - Only http(s) URLs are fetched.
  - Resolve the host, and refuse unless every resolved address `is_global`.
  - Follow redirects by hand, at most 3, checking each one the same way.
  - A `shortcut:` comment notes that DNS can change between the check and the connection. That's acceptable for a local CLI.
  - It never sends `GITHUB_TOKEN`.
  - It returns `Page(url, final_url, text)`.
- [ ] Search uses Tavily with direct HTTPS requests through `httpx`, not the Tavily SDK:
  - the key comes from `TAVILY_API_KEY`;
  - it returns at most 5 URLs, and URLs only.
- [ ] The guard follows Interfaces > Guard matching:
  - only pages shown in this branch count;
  - a page is keyed by both its requested and its final URL, without fragment or trailing slash;
  - rejection reasons are "source not shown in this branch" and "evidence not found in source";
  - a linked-page Claim whose tag isn't one of this Seed's Releases in the window is rejected with "release tag not in window".
- [ ] A rule in the Researcher's prompt: a Claim about why a change matters must rest on Evidence that states the reason.
- [ ] Tests on the real adapter, using `httpx.MockTransport` and a stubbed resolver:
  - private, loopback and link-local addresses are refused;
  - a redirect to a private address is refused;
  - more than 3 redirects are refused;
  - the GitHub token is never sent;
  - the Tavily request has the right shape.
- [ ] Seam 1 tests:
  - a Claim citing a fetched page passes the guard;
  - a Claim citing an unfetched URL is rejected with "source not shown in this branch";
  - a broken link reaches the Researcher as a tool error without failing the branch;
  - a tag outside the window is rejected with "release tag not in window".

## Contract
- Interfaces:
  - Ports: `fetch`, `search`, `WebError`;
  - Model replies: the tools;
  - Guard matching.
- Module paths (pinned by the builder, for the black-box tester):
  - `from research_agent.ports import Page, WebError, Web`: `Page(url, final_url, text)`, `WebError(kind, message)` with `.kind` and `.message`.
  - `from research_agent.web import GitHubWeb`: `GitHubWeb(token=None, *, transport=None, sleep=..., clock=..., resolve=callable(host) -> list[str], fetch_max_chars=None)`. `.fetch(url) -> Page` and `.search(query) -> list[str]` are methods of it. `resolve` is the stubbed resolver seam; the default does a real DNS lookup. `transport` serves both GitHub and page requests.
  - `from research_agent.guard import guard_reason`: `guard_reason(source_url, evidence, release_tag, releases, pages=None)`, `pages` maps `url_key(url)` to fetched text.
  - Graph: `build_graph(llm, web)` and `build_branch_graph(llm, web)`; `run_watch(..., web=...)` is unchanged.
  - Tool names the Researcher sees: `submit_claims`, `fetch` (arg `url`), `search` (arg `query`). A failed call comes back as a `tool` message `error: <kind>: <message>`.
  - `WebError.kind` values from fetch: `BadUrl`, `ResolveError`, `PrivateAddress`, `BadRedirect`, `TooManyRedirects`, `UnsupportedContent`, or an httpx exception class name; from search: `NoApiKey` or an httpx/parse exception class name.
- Env: `TAVILY_API_KEY`, `FETCH_MAX_CHARS`.
- Guard reasons: exactly the three strings in Interfaces > Claims, checks and drafts.
