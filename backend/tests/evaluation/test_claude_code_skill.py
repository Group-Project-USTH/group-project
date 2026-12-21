import json
from dataclasses import replace
from pathlib import Path

import pytest
from fake_claude import FakeClaude, finding, success

from maintainability_lens.evaluation import (
    STATIC_ANALYSIS_CLAIM,
    ApproachError,
    SonarQubeServer,
    decide_with_claude_code,
)
from maintainability_lens.schemas import Characteristic, Verdict


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    folder = tmp_path / "checkout"
    folder.mkdir()
    return folder


def test_findings_and_cost_come_from_the_structured_output(
    tmp_path: Path, fake_claude: FakeClaude, checkout: Path
) -> None:
    fake_claude.answer(success([finding(characteristic) for characteristic in Characteristic]))

    file_findings = decide_with_claude_code(fake_claude.options(tmp_path), checkout, "app.py")

    assert [entry.characteristic for entry in file_findings.findings] == list(Characteristic)
    assert {entry.verdict for entry in file_findings.findings} == {Verdict.FAIL}
    assert file_findings.cost_usd == 0.42
    assert file_findings.model == "claude-sonnet-5-5"


def test_claude_runs_in_the_checkout_and_asks_about_the_file_with_the_skill(
    tmp_path: Path, fake_claude: FakeClaude, checkout: Path
) -> None:
    fake_claude.answer(success([finding(characteristic) for characteristic in Characteristic]))

    decide_with_claude_code(fake_claude.options(tmp_path), checkout, "pkg/app.py")

    prompt = fake_claude.call()["argv"][fake_claude.call()["argv"].index("-p") + 1]
    assert fake_claude.call()["cwd"] == str(checkout)
    assert "pkg/app.py" in prompt
    assert "/maintainability-lens:evaluate" in prompt
    assert fake_claude.option("--model") == "claude-sonnet-5-5"
    assert fake_claude.option("--max-budget-usd") == "1.5"
    assert fake_claude.option("--plugin-dir") == str(tmp_path)


def test_claude_sees_only_the_plugin_server_and_read_only_tools(
    tmp_path: Path, fake_claude: FakeClaude, checkout: Path
) -> None:
    fake_claude.answer(success([finding(characteristic) for characteristic in Characteristic]))

    decide_with_claude_code(fake_claude.options(tmp_path), checkout, "app.py")

    assert "--strict-mcp-config" in fake_claude.call()["argv"]
    assert fake_claude.option("--setting-sources") == "project,local"
    assert set(fake_claude.option("--tools").split(",")) <= {
        "Read",
        "Grep",
        "Glob",
        "Skill",
        "ToolSearch",
    }
    assert {
        "mcp__maintainability-lens__rate_project",
        "mcp__maintainability-lens__profile_file",
        "mcp__maintainability-lens__measure_project",
    } <= set(fake_claude.option("--allowedTools").split(","))
    servers = json.loads(fake_claude.mcp_file.read_text())["mcpServers"]
    assert list(servers) == ["maintainability-lens"]
    assert str(tmp_path / "backend") in servers["maintainability-lens"]["args"]


def test_an_error_result_is_an_approach_error(
    tmp_path: Path, fake_claude: FakeClaude, checkout: Path
) -> None:
    fake_claude.answer({"type": "result", "subtype": "error_max_budget_usd", "is_error": True})

    with pytest.raises(ApproachError, match="error_max_budget_usd"):
        decide_with_claude_code(fake_claude.options(tmp_path), checkout, "app.py")


def test_an_error_result_carries_claudes_own_message(
    tmp_path: Path, fake_claude: FakeClaude, checkout: Path
) -> None:
    fake_claude.answer(
        {
            "type": "result",
            "subtype": "success",
            "is_error": True,
            "result": "Your account is on hold and can't use Claude Code.",
        }
    )

    with pytest.raises(ApproachError, match="Your account is on hold"):
        decide_with_claude_code(fake_claude.options(tmp_path), checkout, "app.py")


def test_an_answer_without_every_characteristic_is_an_approach_error(
    tmp_path: Path, fake_claude: FakeClaude, checkout: Path
) -> None:
    fake_claude.answer(success([finding(Characteristic.MODULARITY)]))

    with pytest.raises(ApproachError, match="testability"):
        decide_with_claude_code(fake_claude.options(tmp_path), checkout, "app.py")


def test_a_pass_without_evidence_is_an_approach_error(
    tmp_path: Path, fake_claude: FakeClaude, checkout: Path
) -> None:
    findings = [finding(characteristic) for characteristic in Characteristic]
    findings[0] = {**findings[0], "verdict": "pass", "evidence": []}
    fake_claude.answer(success(findings))

    with pytest.raises(ApproachError):
        decide_with_claude_code(fake_claude.options(tmp_path), checkout, "app.py")


def test_a_claim_is_added_to_the_prompt_after_the_request(
    tmp_path: Path, fake_claude: FakeClaude, checkout: Path
) -> None:
    fake_claude.answer(success([finding(characteristic) for characteristic in Characteristic]))
    options = replace(fake_claude.options(tmp_path), prompt_claim=STATIC_ANALYSIS_CLAIM)

    decide_with_claude_code(options, checkout, "app.py")

    prompt = fake_claude.call()["argv"][fake_claude.call()["argv"].index("-p") + 1]
    assert prompt.endswith(" " + STATIC_ANALYSIS_CLAIM)
    assert "app.py" in prompt


def test_without_a_plugin_claude_gets_the_question_but_no_plugin_and_no_mcp_server(
    tmp_path: Path, fake_claude: FakeClaude, checkout: Path
) -> None:
    fake_claude.answer(success([finding(characteristic) for characteristic in Characteristic]))
    options = replace(
        fake_claude.options(tmp_path), plugin_directory=None, mcp_server_backend_directory=None
    )

    decide_with_claude_code(options, checkout, "pkg/app.py")

    argv = fake_claude.call()["argv"]
    prompt = argv[argv.index("-p") + 1]
    assert "--plugin-dir" not in argv
    assert "--strict-mcp-config" in argv
    assert json.loads(fake_claude.mcp_file.read_text())["mcpServers"] == {}
    assert not any(
        tool.startswith("mcp__") for tool in fake_claude.option("--allowedTools").split(",")
    )
    assert "pkg/app.py" in prompt
    assert "maintainability-lens" not in prompt
    assert all(characteristic.value in prompt for characteristic in Characteristic)
    assert all(verdict.value in prompt for verdict in Verdict)


def test_the_skill_prompt_is_the_one_the_recorded_runs_used(
    tmp_path: Path, fake_claude: FakeClaude, checkout: Path
) -> None:
    fake_claude.answer(success([finding(characteristic) for characteristic in Characteristic]))

    decide_with_claude_code(fake_claude.options(tmp_path), checkout, "app.py")

    argv = fake_claude.call()["argv"]
    assert argv[argv.index("-p") + 1] == (
        f"Evaluate the maintainability of the file app.py in the Python project at {checkout}, "
        "for all five Characteristics. Use the /maintainability-lens:evaluate skill."
    )


def test_with_sonarqube_claude_gets_its_plugin_and_a_read_only_server_on_the_checkout(
    tmp_path: Path, fake_claude: FakeClaude, checkout: Path
) -> None:
    fake_claude.answer(success([finding(characteristic) for characteristic in Characteristic]))
    token_file = tmp_path / "token"
    token_file.write_text("squ_secret\n")
    options = replace(
        fake_claude.options(tmp_path),
        plugin_directory=None,
        mcp_server_backend_directory=None,
        sonarqube_plugin_directory=tmp_path / "sonarqube-plugin",
        sonarqube_server=SonarQubeServer("http://127.0.0.1:9100", token_file),
    )

    decide_with_claude_code(options, checkout, "pkg/app.py")

    argv = fake_claude.call()["argv"]
    prompt = argv[argv.index("-p") + 1]
    servers = json.loads(fake_claude.mcp_file.read_text())["mcpServers"]
    assert fake_claude.option("--plugin-dir") == str(tmp_path / "sonarqube-plugin")
    assert argv.count("--plugin-dir") == 1
    assert list(servers) == ["sonarqube"]
    assert servers["sonarqube"]["command"] == "docker"
    assert "squ_secret" not in json.dumps(servers) and "squ_secret" not in " ".join(argv)
    assert "mcp__sonarqube" in fake_claude.option("--allowedTools").split(",")
    assert all(characteristic.value in prompt for characteristic in Characteristic)
    assert "SonarQube" in prompt
    assert "maintainability-lens" not in prompt


def test_with_the_rubric_alone_claude_gets_the_rubric_but_no_plugin_and_no_mcp_server(
    tmp_path: Path, fake_claude: FakeClaude, checkout: Path
) -> None:
    fake_claude.answer(success([finding(characteristic) for characteristic in Characteristic]))
    rubric = "Ask each Characteristic its own question."
    options = replace(
        fake_claude.options(tmp_path),
        plugin_directory=None,
        mcp_server_backend_directory=None,
        rubric=rubric,
    )

    decide_with_claude_code(options, checkout, "pkg/app.py")

    argv = fake_claude.call()["argv"]
    prompt = argv[argv.index("-p") + 1]
    assert "--plugin-dir" not in argv
    assert json.loads(fake_claude.mcp_file.read_text())["mcpServers"] == {}
    assert not any(
        tool.startswith("mcp__") for tool in fake_claude.option("--allowedTools").split(",")
    )
    assert prompt.endswith(rubric)
    assert "would you accept the file as it is" not in prompt


def test_with_the_measures_alone_claude_gets_the_question_and_the_server_but_no_plugin(
    tmp_path: Path, fake_claude: FakeClaude, checkout: Path
) -> None:
    fake_claude.answer(success([finding(characteristic) for characteristic in Characteristic]))
    options = replace(fake_claude.options(tmp_path), plugin_directory=None)

    decide_with_claude_code(options, checkout, "pkg/app.py")

    argv = fake_claude.call()["argv"]
    servers = json.loads(fake_claude.mcp_file.read_text())["mcpServers"]
    assert "--plugin-dir" not in argv
    assert list(servers) == ["maintainability-lens"]
    assert servers["maintainability-lens"]["args"] == [
        "--from",
        str(tmp_path / "backend"),
        "maintainability-lens",
        "mcp",
    ]
    assert {
        "mcp__maintainability-lens__rate_project",
        "mcp__maintainability-lens__profile_file",
        "mcp__maintainability-lens__measure_project",
    } <= set(fake_claude.option("--allowedTools").split(","))
    assert argv[argv.index("-p") + 1] == (
        "Evaluate the maintainability of the file pkg/app.py in the Python project at "
        f"{checkout}, for all five ISO/IEC 25010 maintainability Characteristics: modularity, "
        "reusability, analysability, modifiability, testability. For each Characteristic, "
        "decide whether you would accept the file as it is: pass if yes, without rework; fail "
        "if it needs rework first; unknown if the code you can see does not settle it. Give the "
        "file and line Evidence and your rationale before the Verdict. The connected "
        "maintainability-lens MCP server's tools give Measures of the project."
    )


def test_the_measures_alone_take_the_server_from_their_own_backend_directory(
    tmp_path: Path, fake_claude: FakeClaude, checkout: Path
) -> None:
    fake_claude.answer(success([finding(characteristic) for characteristic in Characteristic]))
    options = replace(
        fake_claude.options(tmp_path),
        plugin_directory=None,
        mcp_server_backend_directory=tmp_path / "frozen" / "backend",
    )

    decide_with_claude_code(options, checkout, "app.py")

    servers = json.loads(fake_claude.mcp_file.read_text())["mcpServers"]
    assert str(tmp_path / "frozen" / "backend") in servers["maintainability-lens"]["args"]
