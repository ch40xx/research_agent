# Research agent

Tracks what changed on a chosen topic over a time window and reports it with every claim checked against its source.

## Language

**Watch**:
A standing request to track one Topic: the Topic, its Sources, and the time window each Report covers.
_Avoid_: tracker, subscription, job, query

**Topic**:
The subject a Watch follows, e.g. "agent-framework ecosystem".
_Avoid_: domain, theme, area

**Source**:
A place the agent reads from for a Watch, e.g. a project's release notes.
_Avoid_: feed, input, document

**Seed**:
A Source the Watch names up front, as opposed to one the agent finds by following links or searching.
_Avoid_: default source, starting source

**Release**:
A published version of a project a Seed tracks, together with its notes.
_Avoid_: version, update, changelog entry

**Report**:
The output of one run of a Watch: what moved in its time window, with citations.
_Avoid_: digest, summary, newsletter

**Highlights**:
The top of a Report: three supported Claims (none when fewer than three are supported), plus a short summary written only from them.
_Avoid_: TL;DR, top 3, headline

**Claim**:
One factual statement in a Report, resting on a single piece of Evidence.
_Avoid_: fact, finding, statement

**Detail**:
One thing a Claim says that is checked on its own against the Evidence, by the Critic or by whoever labels the Claim; a Claim has one or more.
_Avoid_: fact, assertion, point, atom

**Draft**:
Each version of a Claim the Researcher submits, before any check.
_Avoid_: candidate, attempt

**Evidence**:
The passage quoted from a fetched Source that a Claim rests on.
_Avoid_: snippet, quote, context

**Verdict**:
The critic's ruling on one Claim against its Evidence: supported, partly supported, or unsupported.
_Avoid_: score, grade, label

**Label**:
The ground-truth Verdict for one Claim in the eval set, given by the blind labeller or by the Watcher.
_Avoid_: annotation, gold verdict

## Roles

**Watcher**:
The person who sets up Watches and reads their Reports.
_Avoid_: user, subscriber, reader

**Discovery**:
The part of a run that searches the Topic at large for things no Seed covers, such as a newly launched project.
_Avoid_: exploration, scouting, open search

**Researcher**:
The agent that gathers Sources for a Watch and drafts Claims with their Evidence.
_Avoid_: writer, drafter, worker

**Critic**:
The agent that gives a Verdict on each Claim.
_Avoid_: checker, verifier, judge, reviewer
