from pathlib import Path

from maintainability_lens.evaluation import Approach, load_recorded_findings

DEEPAGENTS_AGENT_LINE = (
    '{"findings": [{"characteristic": "modularity", "evidence": [{"file": "app.py", '
    '"line_start": 1}], "rationale": "one job", "verdict": "pass"}], "cost_usd": null, '
    '"model": "openai:gpt", "file_id": "F01", "approach": "deepagents-agent", "repetition": 0}'
)


def test_findings_recorded_by_the_deepagents_agent_still_load(tmp_path: Path) -> None:
    findings_file = tmp_path / "deepagents-agent.jsonl"
    findings_file.write_text(DEEPAGENTS_AGENT_LINE + "\n")

    [recorded] = load_recorded_findings(findings_file)

    assert recorded.approach is Approach.DEEPAGENTS_AGENT
    assert recorded.findings[0].verdict == "pass"
