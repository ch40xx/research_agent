"""Real Seed, real GitHub, local Ollama. Deselected by default; `make smoke` runs it."""

import pytest

from research_agent.cli import main


@pytest.mark.ollama
def test_cli_runs_a_real_seed_end_to_end(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    # 30 days so the Seed has Releases whatever week this runs in
    watch = tmp_path / "w.toml"
    watch.write_text(
        'name = "smoke"\ntopic = "agent frameworks"\nseeds = ["langchain-ai/langgraph"]\n'
        "window_days = 30\n"
    )
    assert main(["run", str(watch)]) == 0
    (report,) = (tmp_path / "reports" / "smoke").glob("*.md")
    assert "## langchain-ai/langgraph" in report.read_text()
