# <Project name>

<!-- Public front page. Claude Code drafts it during the project; finalize at the last milestone.
Sections to end up with: what it does, architecture diagram, how to run it, eval results (from evals/results/ only), design decisions (link docs/adr/), limitations. -->

## Run

```sh
cp .env.example .env            # optional: GITHUB_TOKEN raises GitHub's rate limit
uv run --env-file .env research-agent run watches/agent-frameworks.toml [--end-date YYYY-MM-DD]
```

Writes `reports/<watch name>/<end date>.md`. The end date defaults to yesterday (UTC). Watch file format: `.scratch/watch-v1/spec.md` > Interfaces > Watch file.
