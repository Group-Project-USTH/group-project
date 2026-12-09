from pathlib import Path

from maintainability_lens.evaluation import (
    Approach,
    ComparisonOutcome,
    PlantedDefect,
    PlantedDefectKind,
    PlantedDefectRuns,
    PlantedLines,
    RecordedFileFindings,
    score_planted_defects,
)
from maintainability_lens.schemas import Characteristic, Evidence, Finding, Verdict

PLANTED_DEFECTS = [
    PlantedDefect(
        planted_id=planted_id,
        file_id=file_id,
        kind=PlantedDefectKind.LONG_FUNCTION,
        patch=Path(f"{planted_id}.patch"),
        planted_lines=[PlantedLines(file="app.py", line_start=10, line_end=50)],
    )
    for planted_id, file_id in (("P01", "F01"), ("P02", "F02"))
]
DETECTION = "detection: fail share on the primary Characteristic, planted minus baseline"
POINTING = "detection that points at the defect: fail share citing the planted lines"


def recorded(
    file_id: str,
    repetition: int,
    verdict: str,
    cited_line: int = 20,
    also_failing: tuple[Characteristic, ...] = (),
) -> RecordedFileFindings:
    findings = [
        Finding(
            characteristic=characteristic,
            verdict=Verdict(verdict)
            if characteristic is Characteristic.ANALYSABILITY
            else Verdict.FAIL
            if characteristic in also_failing
            else Verdict.PASS,
            evidence=[Evidence(file="app.py", line_start=cited_line)],
            rationale="r",
        )
        for characteristic in Characteristic
    ]
    return RecordedFileFindings(
        findings=findings,
        file_id=file_id,
        approach=Approach.CLAUDE_CODE_SKILL,
        repetition=repetition,
        cost_usd=0.25,
    )


def runs(
    planted_verdicts: list[str],
    original_verdicts: list[str] = ["pass"] * 5,
    cited_line: int = 20,
    also_failing: tuple[Characteristic, ...] = (),
) -> PlantedDefectRuns:
    return PlantedDefectRuns(
        planted=[
            recorded(planted_id, repetition, verdict, cited_line, also_failing)
            for planted_id in ("P01", "P02")
            for repetition, verdict in enumerate(planted_verdicts)
        ],
        originals=[
            recorded(file_id, repetition, verdict)
            for file_id in ("F01", "F02")
            for repetition, verdict in enumerate(original_verdicts)
        ],
    )


def score(with_plugin: PlantedDefectRuns, without_plugin: PlantedDefectRuns) -> dict:
    rows = score_planted_defects(PLANTED_DEFECTS, with_plugin, without_plugin, resamples=200)
    return {row.name: row for row in rows}


def test_catching_the_planted_defect_more_often_with_the_plugin_is_judged_better() -> None:
    rows = score(runs(["fail"] * 5), runs(["pass"] * 5))

    detection = rows[DETECTION]
    assert (detection.with_plugin, detection.without_plugin) == (1, 0)
    assert detection.outcome is ComparisonOutcome.WITH_PLUGIN_BETTER


def test_a_fail_that_cites_other_lines_detects_but_does_not_point() -> None:
    rows = score(runs(["fail"] * 5, cited_line=99), runs(["pass"] * 5))

    assert rows[DETECTION].with_plugin == 1
    assert rows[POINTING].with_plugin == 0


def test_a_missing_run_counts_as_not_failing() -> None:
    rows = score(runs(["fail"] * 4), runs(["pass"] * 5))

    assert rows[DETECTION].with_plugin == 0.8


def test_the_baseline_uses_only_the_runs_not_used_to_select_the_originals() -> None:
    selected_but_failing = ["fail", "fail", "fail", "pass", "pass"]

    rows = score(runs(["fail"] * 5, selected_but_failing), runs(["pass"] * 5))

    assert rows["baseline: fail share on the primary Characteristic"].with_plugin == 0


def test_collateral_counts_only_characteristics_the_kind_should_leave_alone() -> None:
    also_expected = (Characteristic.REUSABILITY, Characteristic.TESTABILITY)
    collateral = (Characteristic.MODULARITY,)

    expected_rows = score(runs(["fail"] * 5, also_failing=also_expected), runs(["pass"] * 5))
    collateral_rows = score(runs(["fail"] * 5, also_failing=collateral), runs(["pass"] * 5))

    name = "collateral: fail share elsewhere, planted minus baseline"
    assert expected_rows[name].with_plugin == 0
    assert collateral_rows[name].with_plugin == 1
