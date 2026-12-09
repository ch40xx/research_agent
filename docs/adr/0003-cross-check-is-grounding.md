# Cross-checking means each Claim is checked against its own Evidence, not against a second Source

The critic rules on one Claim at a time, given only that Claim and the passage it quotes, as supported, partly supported or unsupported. The headline eval is the Critic's false-accept rate (ADR-0004), measured against Labels from a blind labeller and audited by the Watcher (ADR-0005).

Amended 2026-12-09 (spec review): this used to name "the support rate against hand-labelled Verdicts", which ADR-0004 and ADR-0005 replaced.

## Considered Options
- Corroboration (two independent Sources must agree): rejected for v1. Release notes are usually the only authoritative Source, so true Claims would fail.
- Corroboration only for Claims backed by secondary Sources: deferred until X lands, since that is where rumours enter.
