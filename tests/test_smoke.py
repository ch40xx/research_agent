"""Real Seed, real GitHub, local Ollama. Deselected by default; `make smoke` runs it."""

import logging
import re

import pytest

from research_agent.cli import main


@pytest.mark.ollama
def test_cli_runs_a_real_seed_end_to_end(tmp_path, monkeypatch, caplog):
    caplog.set_level(logging.INFO)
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
    # a Report with a Seed heading but no Claims passed this test once (a cut-off tool call)
    drafted = [
        int(m.group(1))
        for line in caplog.messages
        if (m := re.fullmatch(r"guard_rejected=\d+ of (\d+)", line))
    ]
    assert sum(drafted) > 0
