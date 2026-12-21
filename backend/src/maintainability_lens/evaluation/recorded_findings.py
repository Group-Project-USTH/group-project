from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from maintainability_lens.schemas import Finding


class Approach(StrEnum):
    SIZE_ONLY = "size-only"
    RATINGS_ONLY = "ratings-only"
    CLAUDE_CODE_SKILL = "claude-code-skill"
    CLAUDE_CODE_WITHOUT_PLUGIN = "claude-code-without-plugin"
    CLAUDE_CODE_SONARQUBE = "claude-code-sonarqube"
    CLAUDE_CODE_RUBRIC_ONLY = "claude-code-rubric-only"
    CLAUDE_CODE_MEASURES_ONLY = "claude-code-measures-only"
    # Why: the DeepAgents agent was removed in phase 6 (ADR 0001), but the Findings it recorded
    # are still scored as an Approach.
    DEEPAGENTS_AGENT = "deepagents-agent"


class FileFindings(BaseModel):
    findings: list[Finding]
    cost_usd: float | None = None
    model: str | None = None


class RecordedFileFindings(FileFindings):
    file_id: str
    approach: Approach
    repetition: int = Field(ge=0)


def is_record(line: str) -> bool:
    try:
        RecordedFileFindings.model_validate_json(line)
    except ValidationError:
        return False
    return True


def load_recorded_findings(findings_file: Path) -> list[RecordedFileFindings]:
    if not findings_file.exists():
        return []
    complete_lines, _, last_line = findings_file.read_text().rpartition("\n")
    lines = complete_lines.splitlines()
    if last_line.strip() and is_record(last_line):
        lines.append(last_line)
    return [RecordedFileFindings.model_validate_json(line) for line in lines if line.strip()]


def end_with_a_complete_record(findings_file: Path) -> None:
    text = findings_file.read_text()
    complete_lines, newline, last_line = text.rpartition("\n")
    if not last_line:
        return
    if is_record(last_line):
        findings_file.write_text(text + "\n")
    else:
        findings_file.write_text(complete_lines + newline)


def keep_latest_records(recorded: list[RecordedFileFindings]) -> list[RecordedFileFindings]:
    latest = {(entry.file_id, entry.repetition): entry for entry in recorded}
    return list(latest.values())


def append_recorded_findings(findings_file: Path, recorded: RecordedFileFindings) -> None:
    findings_file.parent.mkdir(parents=True, exist_ok=True)
    if findings_file.exists():
        end_with_a_complete_record(findings_file)
    with findings_file.open("a") as output:
        output.write(recorded.model_dump_json() + "\n")
