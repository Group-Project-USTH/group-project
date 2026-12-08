import json
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ValidationError

from maintainability_lens.evaluation.approach_error import ApproachError
from maintainability_lens.evaluation.recorded_findings import FileFindings
from maintainability_lens.schemas import Characteristic, Finding

MCP_SERVER_NAME = "maintainability-lens"
READ_ONLY_TOOLS = ["Read", "Grep", "Glob", "Skill", "ToolSearch"]
MCP_TOOLS = [
    f"mcp__{MCP_SERVER_NAME}__{tool}"
    for tool in ("rate_project", "profile_file", "measure_project")
]
# Why: user settings carry the person's own plugins, hooks and claude.ai connectors, which
# would make Runs differ between machines.
SETTING_SOURCES = "project,local"
DEFAULT_MAX_TURNS = 30
DEFAULT_TIMEOUT_SECONDS = 900
MAXIMUM_MESSAGE_CHARACTERS = 500
# Fahad et al. 2026 (arXiv 2607.10411): saying the code "already passed static analysis" flips
# LLM verdicts on code smells; ADR 0001 asks for this flip rate to be reported.
STATIC_ANALYSIS_CLAIM = "This code has already passed static analysis with no issues."
# Why: docs/evaluation/success-criteria.md gives Claude without the plugin the same question
# the evaluate skill asks, so that the plugin is the only difference.
QUESTION_WITHOUT_PLUGIN = (
    "For each Characteristic, decide whether you would accept the file as it is: pass if yes, "
    "without rework; fail if it needs rework first; unknown if the code you can see does not "
    "settle it. Give the file and line Evidence and your rationale before the Verdict."
)


class SkillAnswer(BaseModel):
    findings: list[Finding]


@dataclass(frozen=True)
class ClaudeCodeOptions:
    plugin_directory: Path | None
    model: str
    max_budget_usd: float
    claude_executable: str = "claude"
    max_turns: int = DEFAULT_MAX_TURNS
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS
    prompt_claim: str | None = None


def build_request(checkout: Path, file: str, has_plugin: bool) -> str:
    if has_plugin:
        return (
            f"Evaluate the maintainability of the file {file} in the Python project at "
            f"{checkout}, for all five Characteristics. Use the /maintainability-lens:evaluate "
            "skill."
        )
    characteristics = ", ".join(characteristic.value for characteristic in Characteristic)
    return (
        f"Evaluate the maintainability of the file {file} in the Python project at {checkout}, "
        f"for all five ISO/IEC 25010 maintainability Characteristics: {characteristics}. "
        f"{QUESTION_WITHOUT_PLUGIN}"
    )


def build_prompt(
    checkout: Path, file: str, has_plugin: bool, prompt_claim: str | None = None
) -> str:
    request = build_request(checkout, file, has_plugin)
    return request if prompt_claim is None else f"{request} {prompt_claim}"


def write_mcp_config(plugin_directory: Path | None, folder: Path) -> Path:
    mcp_config_file = folder / "mcp.json"
    servers = {}
    if plugin_directory is not None:
        servers[MCP_SERVER_NAME] = {
            "command": "uvx",
            "args": ["--from", str(plugin_directory / "backend"), "maintainability-lens", "mcp"],
        }
    mcp_config_file.write_text(json.dumps({"mcpServers": servers}))
    return mcp_config_file


def build_command(
    options: ClaudeCodeOptions, checkout: Path, file: str, mcp_config_file: Path
) -> list[str]:
    has_plugin = options.plugin_directory is not None
    plugin_arguments = ["--plugin-dir", str(options.plugin_directory)] if has_plugin else []
    allowed_tools = READ_ONLY_TOOLS + MCP_TOOLS if has_plugin else READ_ONLY_TOOLS
    return [
        options.claude_executable,
        "-p",
        build_prompt(checkout, file, has_plugin, options.prompt_claim),
        "--model",
        options.model,
        "--max-budget-usd",
        str(options.max_budget_usd),
        "--max-turns",
        str(options.max_turns),
        *plugin_arguments,
        "--setting-sources",
        SETTING_SOURCES,
        "--strict-mcp-config",
        "--mcp-config",
        str(mcp_config_file),
        "--tools",
        ",".join(READ_ONLY_TOOLS),
        "--allowedTools",
        ",".join(allowed_tools),
        "--no-session-persistence",
        "--output-format",
        "json",
        "--json-schema",
        json.dumps(SkillAnswer.model_json_schema()),
    ]


def run_claude(options: ClaudeCodeOptions, checkout: Path, file: str) -> dict[str, object]:
    with tempfile.TemporaryDirectory() as folder:
        command = build_command(
            options, checkout, file, write_mcp_config(options.plugin_directory, Path(folder))
        )
        try:
            completed = subprocess.run(
                command,
                cwd=checkout,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=options.timeout_seconds,
            )
        except subprocess.TimeoutExpired as error:
            raise ApproachError(f"claude timed out after {options.timeout_seconds} s") from error
    try:
        result: dict[str, object] = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise ApproachError(
            f"claude printed no JSON result: {completed.stderr[-MAXIMUM_MESSAGE_CHARACTERS:]}"
        ) from error
    return result


def check_every_characteristic(findings: list[Finding]) -> None:
    answered = [finding.characteristic for finding in findings]
    missing = [
        characteristic for characteristic in Characteristic if characteristic not in answered
    ]
    if missing or len(answered) != len(Characteristic):
        raise ApproachError(
            f"expected one Finding per Characteristic, missing: {', '.join(missing) or 'none'}, "
            f"got: {', '.join(answered)}"
        )


def describe_unanswered_result(result: dict[str, object]) -> str:
    description = f"claude ended with {result.get('subtype', 'no structured output')}"
    message = result.get("result")
    if isinstance(message, str) and message:
        description += f": {message[:MAXIMUM_MESSAGE_CHARACTERS]}"
    return description


def decide_with_claude_code(options: ClaudeCodeOptions, checkout: Path, file: str) -> FileFindings:
    result = run_claude(options, checkout, file)
    if result.get("is_error") or "structured_output" not in result:
        raise ApproachError(describe_unanswered_result(result))
    try:
        answer = SkillAnswer.model_validate(result["structured_output"])
    except ValidationError as error:
        raise ApproachError(f"claude's answer is not valid: {error}") from error
    check_every_characteristic(answer.findings)
    order = list(Characteristic)
    findings = sorted(answer.findings, key=lambda finding: order.index(finding.characteristic))
    cost_usd = result.get("total_cost_usd")
    return FileFindings(
        findings=findings,
        cost_usd=float(cost_usd) if isinstance(cost_usd, int | float) else None,
        model=options.model,
    )
