from pathlib import Path

import pytest

from maintainability_lens.evaluation import (
    Approach,
    append_recorded_findings,
    load_recorded_findings,
)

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


def test_a_record_cut_off_by_a_crash_is_ignored_and_then_replaced(tmp_path: Path) -> None:
    findings_file = tmp_path / "deepagents-agent.jsonl"
    findings_file.write_text(DEEPAGENTS_AGENT_LINE + "\n" + DEEPAGENTS_AGENT_LINE[:40])

    assert len(load_recorded_findings(findings_file)) == 1

    [first] = load_recorded_findings(findings_file)
    append_recorded_findings(findings_file, first.model_copy(update={"repetition": 1}))

    assert [entry.repetition for entry in load_recorded_findings(findings_file)] == [0, 1]


def test_a_broken_record_before_the_last_line_is_an_error(tmp_path: Path) -> None:
    findings_file = tmp_path / "deepagents-agent.jsonl"
    findings_file.write_text(DEEPAGENTS_AGENT_LINE[:40] + "\n" + DEEPAGENTS_AGENT_LINE + "\n")

    with pytest.raises(ValueError):
        load_recorded_findings(findings_file)
