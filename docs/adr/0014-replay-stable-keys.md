# Record/replay stores responses under stable keys, not request hashes

Both ports can be wrapped by a recorder and a replayer. The recorder saves responses only, never requests, so no API key or token ends up in a recording. Responses are stored under stable keys:
- Web: the operation plus the Seed and window, the URL, or the query.
- LLM: the branch, the role, and the turn number within that branch. The three calls after the merge use the branch name `merge`. Eval calls are keyed by model and labelled-set row, so the three Critic models never overwrite each other's recordings.

The replayer raises an error naming any key it has no recording for. The CLI tests in Seam 2 run offline on these recordings. MCP doesn't need replay, because its tests read a seeded store.

## Considered Options
- Key each response on a hash of the whole request: rejected. LLM requests contain the prompt, so every prompt edit would break every recording, and re-recording needs a live run against a web that changes every week. Normalising requests and versioning prompts alongside recordings would keep that fragile design and add bookkeeping on top.
- A hand-written LLM script file for the CLI tests, as in Seam 1: rejected. Recorded output from a real model also tests parsing of real model output.

## Consequences
- After a prompt edit, replay still serves the old model output. Prompt quality is judged by evals and live runs, not by replay.
- Check whether an existing HTTP record/replay library covers the Web port before writing a custom recorder.
