# Evals

## Building the labelled set (ADR-0005)

Run these in order. Each step reads the file the one before wrote. This is how the first set was built; for new rows, steps 2-5 change as in "Adding fresh rows" below. Row fields: `.scratch/watch-v1/spec.md` > Interfaces > Labelled set.

1. **Export** first drafts from the store (Discovery included, seed 0, before any Critic Verdict):
   `uv run research-agent export --watch NAME --out evals/labelled.jsonl [--n 100]`
   It refuses to overwrite an existing file, so labels are never lost.
2. **Perturbed copies**, by a fresh subagent. It appends rows with `perturbed: true` and `id` `<source id>#p<n>`: wrong version, swapped feature, overstated scope. Target about 150 rows with at least 50 not supported.
3. **Blind labels**, by a *different* fresh subagent that sees only `claim` and `evidence` of each row, never `perturbed` or any Verdict. It fills `model_label` with `supported`, `partly_supported` or `unsupported`.
4. **Split**: `uv run research-agent labels split evals/labelled.jsonl`
   Only rows with no split get one (dev gets a third of each label, rounded down), so re-running after adding rows never moves old ones. Builders tune prompts on dev only.
5. **Audit sample**: `uv run research-agent labels audit evals/labelled.jsonl --out audit.jsonl`
   15 rows the model labelled supported, 15 not supported (partly counts as not). It refuses if either class is short. It samples only rows with no `human_label`, so a repeat audit draws fresh rows.
6. **The Watcher labels `audit.jsonl`** by filling `human_label`, without looking at `model_label`.
7. **Agree**: `uv run research-agent labels agree evals/labelled.jsonl audit.jsonl`
   Human labels go into the set (`label_source: human`) and `evals/audit_result.json` is written. If `passed` is false (under 27 of 30), no headline number is published: fix the labeller prompt and relabel from step 3, then audit again from step 5: the repeat draws 30 fresh rows, never a relabel of the ones already seen.

## Adding fresh rows (ADR-0020)

Steps 2-5 above built the first set. For new rows they change:

- **No perturbed copies.** Fresh rows are real Researcher first Drafts only, Discovery excluded (it searches today's web, so backfilled weeks repeat its Claims).
- **Split at selection.** Every fresh row is `holdout`, set by the recipe below; `labels split` then moves nothing.
- **Blind labels under the rubric.** The labeller gets `evals/LABELLING.md`, and fresh rows mixed with unaudited dev rows under opaque keys, never ids. If the rubric's rule text changes, every row with no human label is relabelled.
- **Audit the holdout only:** `uv run research-agent labels audit evals/labelled.jsonl --split holdout --out evals/audit.jsonl`. Shuffle its lines before labelling: it lists the 15 model-supported rows first. Keep earlier audits as `audit-N.jsonl` / `audit-N_result.json` so `agree` doesn't overwrite them.

Selection recipe (step 4 of the fresh-labelled-set spec). Save the block below as `select_fresh.py` (not `select.py`: that name shadows the stdlib `select` module). Export to a new file, then run it with that file and the comma-separated new end dates. It keeps real first Drafts from those weeks only, drops Discovery rows and exact duplicate Claims, marks the rest `holdout`, and appends them.

```sh
uv run research-agent export --watch agent-frameworks --out FRESH --n 100000
uv run python select_fresh.py FRESH 2026-10-21,2026-10-28,2026-11-04,2026-11-11
```

```python
import sys
from pathlib import Path

from research_agent import labels

fresh_path, dates = Path(sys.argv[1]), set(sys.argv[2].split(","))
set_path = Path("evals/labelled.jsonl")
old = labels.read_rows(set_path)
old_ids, seen = {r.id for r in old}, {r.claim for r in old}
kept, dropped = [], {"other_date": 0, "discovery": 0, "dup_claim": 0}
for r in sorted(labels.read_rows(fresh_path), key=lambda r: r.id):
    _, end, claim_id = r.id.split("/", 2)
    if end not in dates:
        dropped["other_date"] += 1
    elif claim_id.startswith("discovery-"):
        dropped["discovery"] += 1
    elif r.claim in seen:
        dropped["dup_claim"] += 1
    else:
        seen.add(r.claim)
        kept.append(r.model_copy(update={"split": "holdout", "perturbed": False}))
assert not {r.id for r in kept} & old_ids, "id collision"
assert not any(r.id.split("/", 2)[2].startswith("discovery-") for r in kept)
assert all(r.split == "holdout" for r in kept)
assert len({r.claim for r in kept}) == len(kept)
assert not {r.claim for r in kept} & {r.claim for r in old}
print(f"kept={len(kept)} dropped={dropped}")
for d in sorted(dates):
    print(d, sum(r.id.split("/")[1] == d for r in kept))
if len(kept) < 60:
    sys.exit("fewer than 60 rows kept: ask the Watcher before labelling")
labels.write_rows(set_path, old + kept)
```

## Calibration draw (once only)

Step 6 of the fresh-labelled-set spec: 10 model-supported and 10 model-not-supported dev rows with no human label, into `evals/calibration.jsonl` for the Watcher to label blind under `evals/LABELLING.md`.

```python
import json
import random
from pathlib import Path

from research_agent import labels

rows = labels.read_rows(Path("evals/labelled.jsonl"))
pool = sorted((r for r in rows if r.split == "dev" and not r.human_label), key=lambda r: r.id)
sup = [r for r in pool if r.model_label == "supported"]
nsup = [r for r in pool if r.model_label in ("partly_supported", "unsupported")]
assert len(sup) >= 10 and len(nsup) >= 10, (len(sup), len(nsup))
rng = random.Random(0)
picked = rng.sample(sup, 10) + rng.sample(nsup, 10)
rng.shuffle(picked)  # mixed order, so position doesn't reveal the model label
assert len({r.id for r in picked}) == 20
out = Path("evals/calibration.jsonl")
assert not out.exists(), "calibration is drawn once only"
out.write_text(
    "".join(
        json.dumps({"id": r.id, "claim": r.claim, "evidence": r.evidence, "human_label": None})
        + "\n"
        for r in picked
    )
)
print(f"wrote 20 rows to {out} (pool: {len(sup)} supported, {len(nsup)} not)")
```
