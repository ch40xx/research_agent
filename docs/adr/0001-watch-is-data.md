# A Watch is data, and the first one is the agent-framework ecosystem

The long-term want is "keep an eye on any topic" (research papers, fashion trends), but only one Topic can be evaluated well now. So the core takes a Watch (Topic, Sources, time window) as input and holds no topic-specific code, and the only Watch built and evaluated first is the agent-framework ecosystem, whose release notes give checkable ground truth.

## Considered Options
- Hard-code the agent-framework Topic: rejected, adding papers later would mean a rewrite.
- A pluggable multi-domain framework from day one: rejected, no way to evaluate domains we don't build.

## Consequences
- Trend detection (e.g. fashion in a city) is explicitly out of scope: the critic can check "the source says X", not "X is a trend". That needs counting signals across Sources over time and its own eval.
- v1 Reports stand alone for their time window; cross-week comparison ("still moving since last week") is deferred because matching the same change across weeks is its own hard problem. Every Report and Claim is stored from day one so it can be added later.
