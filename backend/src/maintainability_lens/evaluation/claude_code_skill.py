import json
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ValidationError

from maintainability_lens.evaluation.approach_error import ApproachError
from maintainability_lens.evaluation.recorded_findings import FileFindings
from maintainability_lens.evaluation.sonarqube_server import (
    SonarQubeServer,
    build_mcp_server_config,
)
from maintainability_lens.schemas import Characteristic, Finding

MCP_SERVER_NAME = "maintainability-lens"
READ_ONLY_TOOLS = ["Read", "Grep", "Glob", "Skill", "ToolSearch"]
MCP_TOOLS = [
    f"mcp__{MCP_SERVER_NAME}__{tool}"
    for tool in ("rate_project", "profile_file", "measure_project")
]
SONARQUBE_MCP_SERVER_NAME = "sonarqube"
SONARQUBE_MCP_TOOLS = [f"mcp__{SONARQUBE_MCP_SERVER_NAME}"]
# Why: the SonarQube plugin has no evaluate skill to name, so the request says where its
# analysis is, as the plugin's own setup does by giving the MCP server a default project.
SONARQUBE_HINT = (
    "The project has been analysed by the connected SonarQube server; use the SonarQube "
    "plugin's tools."
)
# Why: docs/evaluation/light-touch-study.md tells Claude about the server in one sentence, as
# SONARQUBE_HINT does for SonarQube's, and gives it no skill and no rules.
MEASURES_HINT = f"The connected {MCP_SERVER_NAME} MCP server's tools give Measures of the project."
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
    mcp_server_backend_directory: Path | None = None
    sonarqube_plugin_directory: Path | None = None
    sonarqube_server: SonarQubeServer | None = None
    claude_executable: str = "claude"
    max_turns: int = DEFAULT_MAX_TURNS
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS
    prompt_claim: str | None = None
    rubric: str | None = None


def build_request(options: ClaudeCodeOptions, checkout: Path, file: str) -> str:
    if options.plugin_directory is not None:
        return (
            f"Evaluate the maintainability of the file {file} in the Python project at "
            f"{checkout}, for all five Characteristics. Use the /maintainability-lens:evaluate "
            "skill."
        )
    characteristics = ", ".join(characteristic.value for characteristic in Characteristic)
    question = QUESTION_WITHOUT_PLUGIN if options.rubric is None else options.rubric
    request = (
        f"Evaluate the maintainability of the file {file} in the Python project at {checkout}, "
        f"for all five ISO/IEC 25010 maintainability Characteristics: {characteristics}. "
        f"{question}"
    )
    if options.mcp_server_backend_directory is not None:
        request += f" {MEASURES_HINT}"
    if options.sonarqube_server is not None:
        request += f" {SONARQUBE_HINT}"
    return request


def build_prompt(options: ClaudeCodeOptions, checkout: Path, file: str) -> str:
    request = build_request(options, checkout, file)
    return request if options.prompt_claim is None else f"{request} {options.prompt_claim}"


def write_mcp_config(options: ClaudeCodeOptions, checkout: Path, folder: Path) -> Path:
    mcp_config_file = folder / "mcp.json"
    servers: dict[str, object] = {}
    if options.mcp_server_backend_directory is not None:
        servers[MCP_SERVER_NAME] = {
            "command": "uvx",
            "args": [
                "--from",
                str(options.mcp_server_backend_directory),
                "maintainability-lens",
                "mcp",
            ],
        }
    if options.sonarqube_server is not None:
        servers[SONARQUBE_MCP_SERVER_NAME] = build_mcp_server_config(
            options.sonarqube_server, checkout, folder
        )
    mcp_config_file.write_text(json.dumps({"mcpServers": servers}))
    return mcp_config_file


def list_plugin_directories(options: ClaudeCodeOptions) -> list[Path]:
    plugin_directories = [options.plugin_directory, options.sonarqube_plugin_directory]
    return [directory for directory in plugin_directories if directory is not None]


def list_allowed_tools(options: ClaudeCodeOptions) -> list[str]:
    allowed_tools = list(READ_ONLY_TOOLS)
    if options.mcp_server_backend_directory is not None:
        allowed_tools += MCP_TOOLS
    if options.sonarqube_server is not None:
        allowed_tools += SONARQUBE_MCP_TOOLS
    return allowed_tools


def build_command(
    options: ClaudeCodeOptions, checkout: Path, file: str, mcp_config_file: Path
) -> list[str]:
    plugin_arguments = [
        argument
        for directory in list_plugin_directories(options)
        for argument in ("--plugin-dir", str(directory))
    ]
    return [
        options.claude_executable,
        "-p",
        build_prompt(options, checkout, file),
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
        ",".join(list_allowed_tools(options)),
        "--no-session-persistence",
        "--output-format",
        "json",
        "--json-schema",
        json.dumps(SkillAnswer.model_json_schema()),
    ]


def run_claude(options: ClaudeCodeOptions, checkout: Path, file: str) -> dict[str, object]:
    with tempfile.TemporaryDirectory() as folder:
        command = build_command(
            options, checkout, file, write_mcp_config(options, checkout, Path(folder))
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
