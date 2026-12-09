# A run that hits its budget still writes a Report

Each run has explicit limits: by default 10 searches, 30 page fetches, 2 revise rounds, plus a token cap (as in Project 1's ADR-0010). These limits double as the graph's stop conditions. When one is hit, gathering stops, the Critic checks only the Claims already drafted, and the Report's footer states which budget was hit and which releases weren't covered.

## Considered Options
- Fail the run: rejected. A busy week would produce no Report at all.
- Pause and ask to extend: rejected for v1. It blocks an unattended cron run.
