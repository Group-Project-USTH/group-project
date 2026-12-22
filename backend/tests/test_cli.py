import io
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from maintainability_lens import cli
from maintainability_lens.config import EDIT_CHECK_VARIABLE
from maintainability_lens.evaluation.approach_runs import ApproachRunSummary

SAMPLE = Path(__file__).parent / "fixtures" / "sample_project"


def test_measure_prints_project_measures_json(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["measure", "--target", str(SAMPLE)]) == 0

    payload = json.loads(capsys.readouterr().out)
    assert {
        "name": "cyclomatic_complexity",
        "value": 7,
        "function": "process_order",
        "file": "app.py",
        "line_start": 6,
        "line_end": 25,
        "is_test_code": False,
    } in payload["measures"]
    assert payload["unparsed_files"] == []


def test_measure_missing_target_fails_clearly(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["measure", "--target", str(tmp_path / "nope")]) == 1
    assert "error:" in capsys.readouterr().err


def write_evaluation_set(tmp_path: Path) -> Path:
    upstream = tmp_path / "upstream"
    git = ["git", "-C", str(upstream), "-c", "user.name=test", "-c", "user.email=test@example.com"]
    subprocess.run(["git", "init", "-q", str(upstream)], check=True)
    (upstream / "app.py").write_text("def f(x):\n    return x\n")
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "app"], check=True)
    commit = subprocess.run(
        [*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True
    ).stdout.strip()
    evaluation_set_file = tmp_path / "evaluation_set.json"
    evaluation_set_file.write_text(
        json.dumps(
            [
                {
                    "file_id": "F01",
                    "project": "upstream",
                    "licence": "MIT",
                    "repository_url": upstream.as_uri(),
                    "commit": commit,
                    "path": "app.py",
                    "url": upstream.as_uri(),
                }
            ]
        )
    )
    return evaluation_set_file


def test_evaluate_set_records_the_findings_of_an_approach(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    evaluation_set_file = write_evaluation_set(tmp_path)

    code = cli.main(
        [
            "evaluate-set",
            "--approach",
            "size-only",
            "--evaluation-set",
            str(evaluation_set_file),
            "--checkouts",
            str(tmp_path / "checkouts"),
            "--output",
            str(tmp_path / "out"),
        ]
    )

    assert code == 0
    assert len((tmp_path / "out" / "size-only.jsonl").read_text().splitlines()) == 1
    assert "5 new Findings" in capsys.readouterr().out


def write_planted_defect_set(tmp_path: Path) -> Path:
    (tmp_path / "P01.patch").write_text(
        "--- a/app.py\n+++ b/app.py\n@@ -1,2 +1,2 @@\n-def f(x):\n-    return x\n"
        "+def f(tmp):\n+    return tmp\n"
    )
    planted_defect_set_file = tmp_path / "planted_defect_set.json"
    planted_defect_set_file.write_text(
        json.dumps(
            [
                {
                    "planted_id": "P01",
                    "file_id": "F01",
                    "kind": "meaningless_names",
                    "patch": "P01.patch",
                    "planted_lines": [{"file": "app.py", "line_start": 1, "line_end": 2}],
                }
            ]
        )
    )
    return planted_defect_set_file


def test_evaluate_set_runs_the_planted_files_instead_of_their_originals(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    evaluation_set_file = write_evaluation_set(tmp_path)
    planted_defect_set_file = write_planted_defect_set(tmp_path)

    code = cli.main(
        [
            "evaluate-set",
            "--approach",
            "size-only",
            "--evaluation-set",
            str(evaluation_set_file),
            "--planted-defect-set",
            str(planted_defect_set_file),
            "--checkouts",
            str(tmp_path / "checkouts"),
            "--output",
            str(tmp_path / "out"),
        ]
    )

    assert code == 0
    [record] = (tmp_path / "out" / "size-only.jsonl").read_text().splitlines()
    assert json.loads(record)["file_id"] == "P01"
    [planted_checkout] = (tmp_path / "checkouts").glob("*-P01")
    assert (planted_checkout / "app.py").read_text() == "def f(tmp):\n    return tmp\n"


def test_check_planted_defects_reports_each_planted_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    evaluation_set_file = write_evaluation_set(tmp_path)
    planted_defect_set_file = write_planted_defect_set(tmp_path)

    code = cli.main(
        [
            "check-planted-defects",
            "--planted-defect-set",
            str(planted_defect_set_file),
            "--evaluation-set",
            str(evaluation_set_file),
            "--checkouts",
            str(tmp_path / "checkouts"),
        ]
    )

    assert code == 0
    assert "P01 meaningless_names in F01 app.py: ok" in capsys.readouterr().out


def test_check_planted_defects_fails_on_a_patch_that_does_not_apply(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    evaluation_set_file = write_evaluation_set(tmp_path)
    planted_defect_set_file = write_planted_defect_set(tmp_path)
    (tmp_path / "P01.patch").write_text(
        "--- a/app.py\n+++ b/app.py\n@@ -1 +1 @@\n-def g(x):\n+def g(tmp):\n"
    )

    code = cli.main(
        [
            "check-planted-defects",
            "--planted-defect-set",
            str(planted_defect_set_file),
            "--evaluation-set",
            str(evaluation_set_file),
            "--checkouts",
            str(tmp_path / "checkouts"),
        ]
    )

    assert code == 1
    assert "does not apply" in capsys.readouterr().out
    assert not list((tmp_path / "checkouts").glob("*-P01"))


@pytest.mark.parametrize(
    "approach",
    [
        "claude-code-skill",
        "claude-code-without-plugin",
        "claude-code-rubric-only",
        "claude-code-measures-only",
    ],
)
def test_evaluate_set_with_claude_code_needs_a_model(
    approach: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = cli.main(
        [
            "evaluate-set",
            "--approach",
            approach,
            "--checkouts",
            str(tmp_path / "checkouts"),
            "--output",
            str(tmp_path / "out"),
        ]
    )

    assert code == 2
    assert "--model" in capsys.readouterr().err


def test_evaluate_set_serves_the_measures_alone_from_the_plugin_roots_backend(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    evaluation_set_file = write_evaluation_set(tmp_path)
    given: dict[str, Any] = {}

    def record_options(*_: object, **keywords: Any) -> ApproachRunSummary:
        given.update(keywords)
        return ApproachRunSummary()

    monkeypatch.setattr(cli, "run_approach", record_options)

    code = cli.main(
        [
            "evaluate-set",
            "--approach",
            "claude-code-measures-only",
            "--model",
            "claude-opus-5-5",
            "--plugin-dir",
            str(tmp_path / "frozen"),
            "--evaluation-set",
            str(evaluation_set_file),
            "--checkouts",
            str(tmp_path / "checkouts"),
            "--output",
            str(tmp_path / "out"),
        ]
    )

    assert code == 0
    options = given["claude_code_options"]
    assert options.mcp_server_backend_directory == (tmp_path / "frozen" / "backend").resolve()


def test_evaluate_set_no_longer_runs_the_deepagents_agent(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        cli.main(
            [
                "evaluate-set",
                "--approach",
                "deepagents-agent",
                "--checkouts",
                str(tmp_path / "checkouts"),
                "--output",
                str(tmp_path / "out"),
            ]
        )


def test_score_evaluation_prints_each_approachs_pass_share(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    findings = tmp_path / "findings"
    findings.mkdir()
    (findings / "size-only.jsonl").write_text(
        json.dumps(
            {
                "file_id": "F01",
                "approach": "size-only",
                "repetition": 0,
                "findings": [
                    {
                        "characteristic": "testability",
                        "verdict": "fail",
                        "evidence": [{"file": "app.py", "line_start": 1}],
                        "rationale": "300 lines of code",
                    }
                ],
            }
        )
        + "\n"
    )

    code = cli.main(
        [
            "score-evaluation",
            "--findings",
            str(findings),
            "--json-output",
            str(tmp_path / "scores.json"),
        ]
    )

    report = capsys.readouterr().out
    assert code == 0
    assert "| testability | 0.00 |" in report
    scores = json.loads((tmp_path / "scores.json").read_text())
    assert scores["approaches"][0]["pairs"] == 1


def write_skill_findings(
    folder: Path, verdicts: list[str], approach: str = "claude-code-skill", file_id: str = "F01"
) -> Path:
    folder.mkdir()
    lines = [
        json.dumps(
            {
                "file_id": file_id,
                "approach": approach,
                "repetition": repetition,
                "findings": [
                    {
                        "characteristic": "testability",
                        "evidence": [{"file": "app.py", "line_start": 1}],
                        "rationale": "r",
                        "verdict": verdict,
                    }
                ],
            }
        )
        for repetition, verdict in enumerate(verdicts)
    ]
    (folder / f"{approach}.jsonl").write_text("\n".join(lines) + "\n")
    return folder


def test_flip_rate_compares_the_skill_with_and_without_the_claim(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    without_claim = write_skill_findings(tmp_path / "without", ["fail", "fail", "pass"])
    with_claim = write_skill_findings(tmp_path / "with", ["pass", "fail"])

    code = cli.main(
        ["flip-rate", "--findings", str(without_claim), "--claimed-findings", str(with_claim)]
    )

    assert code == 0
    assert "flipped 1 of 2 Verdicts (50.0%), 1 to pass (50.0%); 0 left out" in (
        capsys.readouterr().out
    )


def test_flip_rate_compares_the_chosen_approach(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    approach = "claude-code-without-plugin"
    without_claim = write_skill_findings(tmp_path / "without", ["fail", "fail"], approach)
    with_claim = write_skill_findings(tmp_path / "with", ["pass"], approach)

    code = cli.main(
        [
            "flip-rate",
            "--approach",
            approach,
            "--findings",
            str(without_claim),
            "--claimed-findings",
            str(with_claim),
        ]
    )

    assert code == 0
    assert "flipped 1 of 1 Verdicts" in capsys.readouterr().out


def long_function_edit(project: Path) -> str:
    body = "".join(f"    x = x + {step}\n" for step in range(35))
    (project / "app.py").write_text(f"def grow(x):\n{body}    return x\n")
    return json.dumps(
        {
            "cwd": str(project),
            "tool_name": "Edit",
            "tool_input": {
                "file_path": str(project / "app.py"),
                "old_string": "    return x\n",
                "new_string": f"{body}    return x\n",
            },
        }
    )


def test_edit_hook_tells_claude_about_a_function_that_became_high_risk(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(long_function_edit(tmp_path)))

    assert cli.main(["edit-hook"]) == 0

    output = json.loads(capsys.readouterr().out)
    assert output["hookSpecificOutput"]["hookEventName"] == "PostToolUse"
    assert (
        "grow (lines 1-37): 37 lines of code, high risk for unit size"
        in (output["hookSpecificOutput"]["additionalContext"])
    )


def test_edit_hook_is_silent_when_switched_off(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(long_function_edit(tmp_path)))
    monkeypatch.setenv(EDIT_CHECK_VARIABLE, "false")

    assert cli.main(["edit-hook"]) == 0
    assert capsys.readouterr().out == ""


def test_edit_hook_reports_unreadable_input_on_stderr(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("not json"))

    assert cli.main(["edit-hook"]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert "maintainability-lens edit-hook:" in output.err


def test_compare_approaches_reports_each_row_with_its_interval_and_outcome(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    commit = "a" * 40
    evaluation_set = tmp_path / "evaluation_set.json"
    evaluation_set.write_text(
        json.dumps(
            [
                {
                    "file_id": "F01",
                    "project": "project",
                    "licence": "MIT",
                    "repository_url": "https://example.com/project.git",
                    "commit": commit,
                    "path": "app.py",
                    "url": "https://example.com/app.py",
                }
            ]
        )
    )
    checkout = tmp_path / "checkouts" / f"project-{commit[:12]}"
    checkout.mkdir(parents=True)
    (checkout / "app.py").write_text("x = 1\n")
    skill, without = "claude-code-skill", "claude-code-without-plugin"
    folders = {
        "--with-plugin": write_skill_findings(tmp_path / "with", ["fail"] * 3, skill),
        "--with-plugin-claimed": write_skill_findings(tmp_path / "with-c", ["fail"] * 3, skill),
        "--without-plugin": write_skill_findings(tmp_path / "plain", ["fail"] * 3, without),
        "--without-plugin-claimed": write_skill_findings(tmp_path / "plain-c", ["pass"], without),
    }
    arguments = [part for option, folder in folders.items() for part in (option, str(folder))]

    code = cli.main(
        [
            "compare-approaches",
            *arguments,
            "--evaluation-set",
            str(evaluation_set),
            "--checkouts",
            str(tmp_path / "checkouts"),
        ]
    )

    output = capsys.readouterr().out
    assert code == 0
    assert "on 1 files" in output
    assert (
        "| framing: flip rate with the claim minus the natural flip rate (lower is better) "
        "| 0.0% | 100.0% | -100.0 pt | -100.0 pt to -100.0 pt | with the plugin is better |"
    ) in output


def test_compare_approaches_needs_the_checkouts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    evaluation_set = Path(__file__).parents[1] / "evaluation" / "evaluation_set.json"
    folder = str(tmp_path)

    code = cli.main(
        [
            "compare-approaches",
            "--with-plugin",
            folder,
            "--with-plugin-claimed",
            folder,
            "--without-plugin",
            folder,
            "--without-plugin-claimed",
            folder,
            "--evaluation-set",
            str(evaluation_set),
            "--checkouts",
            str(tmp_path / "none"),
        ]
    )

    assert code == 2
    assert "error: no checkout for F01" in capsys.readouterr().err


def test_score_planted_defects_finds_no_difference_on_a_single_original(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    planted_defect_set = tmp_path / "planted_defect_set.json"
    planted_defect_set.write_text(
        json.dumps(
            [
                {
                    "planted_id": "P01",
                    "file_id": "F01",
                    "kind": "tangled_branching",
                    "patch": "P01.patch",
                    "planted_lines": [{"file": "app.py", "line_start": 1, "line_end": 5}],
                }
            ]
        )
    )
    skill, without = "claude-code-skill", "claude-code-without-plugin"
    folders = {
        "--with-plugin": write_skill_findings(tmp_path / "with", ["fail"] * 5, skill, "P01"),
        "--without-plugin": write_skill_findings(tmp_path / "plain", ["pass"] * 5, without, "P01"),
        "--with-plugin-originals": write_skill_findings(tmp_path / "with-o", ["pass"] * 5, skill),
        "--without-plugin-originals": write_skill_findings(
            tmp_path / "plain-o", ["pass"] * 5, without
        ),
    }
    arguments = [part for option, folder in folders.items() for part in (option, str(folder))]

    code = cli.main(
        ["score-planted-defects", "--planted-defect-set", str(planted_defect_set), *arguments]
    )

    output = capsys.readouterr().out
    assert code == 0
    assert "on 1 planted files from 1 originals" in output
    detection = next(line for line in output.splitlines() if line.startswith("| detection:"))
    assert detection.startswith(
        "| detection: fail share on the primary Characteristic, planted minus baseline "
        "(higher is better) | 100.0% | 0.0% | +100.0 pt | +100.0 pt to +100.0 pt | "
    )
    assert detection.endswith("| no difference |")


def test_score_planted_defects_reads_run_counts_and_baseline_runs_from_flags(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    planted_defect_set = tmp_path / "planted_defect_set.json"
    planted_defect_set.write_text(
        json.dumps(
            [
                {
                    "planted_id": "P01",
                    "file_id": "F01",
                    "kind": "tangled_branching",
                    "patch": "P01.patch",
                    "planted_lines": [{"file": "app.py", "line_start": 1, "line_end": 5}],
                }
            ]
        )
    )
    skill, without = "claude-code-skill", "claude-code-without-plugin"
    failing_first_three = ["fail", "fail", "fail", "pass", "pass"]
    folders = {
        "--with-plugin": write_skill_findings(tmp_path / "with", failing_first_three, skill, "P01"),
        "--without-plugin": write_skill_findings(tmp_path / "plain", ["pass"] * 5, without, "P01"),
        "--with-plugin-originals": write_skill_findings(tmp_path / "with-o", ["pass"] * 5, skill),
        "--without-plugin-originals": write_skill_findings(
            tmp_path / "plain-o", ["pass"] * 5, without
        ),
    }
    arguments = [part for option, folder in folders.items() for part in (option, str(folder))]

    code = cli.main(
        [
            "score-planted-defects",
            "--planted-defect-set",
            str(planted_defect_set),
            *arguments,
            "--planted-repetitions",
            "3",
            "--baseline-repetitions",
            "0",
            "1",
            "2",
        ]
    )

    output = capsys.readouterr().out
    assert code == 0
    detection = next(line for line in output.splitlines() if line.startswith("| detection:"))
    assert "| 100.0% | 0.0% | +100.0 pt |" in detection


def test_score_planted_defects_adds_the_targeted_kinds_and_the_guard_only_when_asked(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    planted_defect_set = tmp_path / "planted_defect_set.json"
    planted_defect_set.write_text(
        json.dumps(
            [
                {
                    "planted_id": "P01",
                    "file_id": "F01",
                    "kind": "tangled_branching",
                    "patch": "P01.patch",
                    "planted_lines": [{"file": "app.py", "line_start": 1, "line_end": 5}],
                }
            ]
        )
    )
    skill, without = "claude-code-measures-only", "claude-code-without-plugin"
    folders = {
        "--findings": write_skill_findings(tmp_path / "with", ["fail"] * 5, skill, "P01"),
        "--against-findings": write_skill_findings(
            tmp_path / "plain", ["pass"] * 5, without, "P01"
        ),
        "--originals": write_skill_findings(tmp_path / "with-o", ["pass"] * 5, skill),
        "--against-originals": write_skill_findings(tmp_path / "plain-o", ["pass"] * 5, without),
    }
    arguments = [
        "score-planted-defects",
        "--planted-defect-set",
        str(planted_defect_set),
        "--approach",
        skill,
        "--against",
        without,
        *[part for option, folder in folders.items() for part in (option, str(folder))],
    ]

    cli.main(arguments)
    earlier = capsys.readouterr().out
    code = cli.main([*arguments, "--targeted-kinds-and-guard"])
    output = capsys.readouterr().out

    assert code == 0
    assert "Claude Code with the Measures alone against without the plugin" in output
    assert "| detection, targeted kinds:" not in earlier and "Claim:" not in earlier
    assert "| detection, targeted kinds: fail share on the primary Characteristic" in output
    assert "| guard: pass share on the originals" in output
    assert output.splitlines()[-1].endswith("So with the Measures alone is not shown better.")

    code = cli.main([*arguments, "--state-and-dependency-claim"])
    narrow_claim = capsys.readouterr().out.splitlines()[-1]

    assert code == 0
    assert narrow_claim.startswith(
        "Claim, on the module state and hard-wired dependency kinds only: "
    )
    with pytest.raises(SystemExit):
        cli.main([*arguments, "--state-and-dependency-claim", "--targeted-kinds-and-guard"])
