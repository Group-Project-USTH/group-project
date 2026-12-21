from pathlib import Path

from maintainability_lens.evaluation import (
    Approach,
    ComparisonOutcome,
    PlantedDefect,
    PlantedDefectKind,
    PlantedDefectRuns,
    PlantedLines,
    RecordedFileFindings,
    RunRepetitions,
    score_planted_defects,
)
from maintainability_lens.schemas import Characteristic, Evidence, Finding, Verdict

ORIGINAL_COUNT = 12
PLANTED_DEFECTS = [
    PlantedDefect(
        planted_id=planted_id,
        file_id=file_id,
        kind=PlantedDefectKind.LONG_FUNCTION,
        patch=Path(f"{planted_id}.patch"),
        planted_lines=[PlantedLines(file="app.py", line_start=10, line_end=50)],
    )
    for planted_id, file_id in (
        (f"P{number:02d}", f"F{number:02d}") for number in range(1, ORIGINAL_COUNT + 1)
    )
]
FIRST_AND_FRESH_SET_REPETITIONS = RunRepetitions()
DETECTION = "detection: fail share on the primary Characteristic, planted minus baseline"
POINTING = (
    "detection that points at the defect: fail share citing the planted lines, minus baseline"
)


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
    other_originals: tuple[str, ...] = (),
) -> PlantedDefectRuns:
    return PlantedDefectRuns(
        planted=[
            recorded(planted_defect.planted_id, repetition, verdict, cited_line, also_failing)
            for planted_defect in PLANTED_DEFECTS
            for repetition, verdict in enumerate(planted_verdicts)
        ],
        originals=[
            recorded(file_id, repetition, verdict)
            for file_id in [planted_defect.file_id for planted_defect in PLANTED_DEFECTS]
            + list(other_originals)
            for repetition, verdict in enumerate(original_verdicts)
        ],
    )


def score(
    with_plugin: PlantedDefectRuns,
    without_plugin: PlantedDefectRuns,
    planted_defects: list[PlantedDefect] = PLANTED_DEFECTS,
    repetitions: RunRepetitions = FIRST_AND_FRESH_SET_REPETITIONS,
) -> dict:
    rows = score_planted_defects(
        planted_defects, with_plugin, without_plugin, resamples=1000, repetitions=repetitions
    )
    return {row.name: row for row in rows}


def test_catching_the_planted_defect_more_often_with_the_plugin_is_judged_better() -> None:
    rows = score(runs(["fail"] * 5), runs(["pass"] * 5))

    detection = rows[DETECTION]
    assert (detection.compared, detection.against) == (1, 0)
    assert detection.adjusted_p_value is not None and detection.adjusted_p_value < 0.05
    assert detection.outcome is ComparisonOutcome.COMPARED_BETTER


def test_a_difference_on_one_original_alone_is_not_judged_better() -> None:
    with_plugin = runs(["pass"] * 5)
    one_original_caught = [
        entry.model_copy(update={"findings": failing_analysability(entry)})
        if entry.file_id == "P01"
        else entry
        for entry in with_plugin.planted
    ]
    with_plugin = PlantedDefectRuns(planted=one_original_caught, originals=with_plugin.originals)

    rows = score(with_plugin, runs(["pass"] * 5))

    assert rows[DETECTION].compared == 1 / ORIGINAL_COUNT
    assert rows[DETECTION].outcome is ComparisonOutcome.NO_DIFFERENCE


def failing_analysability(entry: RecordedFileFindings) -> list[Finding]:
    return [
        finding.model_copy(update={"verdict": Verdict.FAIL})
        if finding.characteristic is Characteristic.ANALYSABILITY
        else finding
        for finding in entry.findings
    ]


def test_a_fail_that_cites_other_lines_detects_but_does_not_point() -> None:
    rows = score(runs(["fail"] * 5, cited_line=99), runs(["pass"] * 5))

    assert rows[DETECTION].compared == 1
    assert rows[POINTING].compared == 0


def test_pointing_subtracts_the_fail_share_on_the_original() -> None:
    failing_in_the_baseline_runs = ["pass", "pass", "pass", "fail", "fail"]

    rows = score(runs(["fail"] * 5, failing_in_the_baseline_runs), runs(["pass"] * 5))

    assert rows[POINTING].compared == 0


def test_the_originals_rows_count_every_original_and_every_run() -> None:
    rows = score(
        runs(["fail"] * 5, other_originals=("F99",)),
        runs(["fail"] * 5, ["fail"] * 5, other_originals=("F99",)),
    )

    pass_share = rows["originals: pass share"]
    assert (pass_share.compared, pass_share.against) == (1, 0.8)
    stability = rows["originals: stability, share of pairs with one Verdict in every Run"]
    assert stability.compared == 1


def test_a_missing_run_counts_as_not_failing() -> None:
    rows = score(runs(["fail"] * 4), runs(["pass"] * 5))

    assert rows[DETECTION].compared == 0.8


def test_the_baseline_uses_only_the_runs_not_used_to_select_the_originals() -> None:
    selected_but_failing = ["fail", "fail", "fail", "pass", "pass"]

    rows = score(runs(["fail"] * 5, selected_but_failing), runs(["pass"] * 5))

    assert rows["baseline: fail share on the primary Characteristic"].compared == 0


def test_collateral_counts_only_characteristics_the_kind_should_leave_alone() -> None:
    also_expected = (Characteristic.REUSABILITY, Characteristic.TESTABILITY)
    collateral = (Characteristic.MODULARITY,)

    expected_rows = score(runs(["fail"] * 5, also_failing=also_expected), runs(["pass"] * 5))
    collateral_rows = score(runs(["fail"] * 5, also_failing=collateral), runs(["pass"] * 5))

    name = "collateral: fail share elsewhere, planted minus baseline"
    assert expected_rows[name].compared == 0
    assert collateral_rows[name].compared == 1


def test_only_the_rows_after_overall_detection_are_adjusted_for_multiple_rows() -> None:
    rows = score(runs(["fail"] * 5), runs(["pass"] * 5))

    detection, pointing = rows[DETECTION], rows[POINTING]
    assert detection.adjusted_p_value == detection.p_value
    assert pointing.p_value is not None and pointing.adjusted_p_value is not None
    assert pointing.adjusted_p_value > pointing.p_value


BENIGN_CONTROLS = [
    PlantedDefect(
        planted_id=f"B{number:02d}",
        file_id=f"F{number:02d}",
        kind=PlantedDefectKind.BENIGN_LONG_MAPPING,
        patch=Path(f"B{number:02d}.patch"),
        planted_lines=[PlantedLines(file="app.py", line_start=10, line_end=50)],
    )
    for number in range(1, ORIGINAL_COUNT + 1)
]
BENIGN = "benign controls: fail share on the primary Characteristic, changed minus baseline"


def with_benign_runs(runs_of_planted: PlantedDefectRuns, verdict: str) -> PlantedDefectRuns:
    return PlantedDefectRuns(
        planted=runs_of_planted.planted
        + [
            recorded(benign.planted_id, repetition, verdict)
            for benign in BENIGN_CONTROLS
            for repetition in range(5)
        ],
        originals=runs_of_planted.originals,
    )


def test_a_failed_benign_control_counts_as_a_false_alarm_and_not_as_detection() -> None:
    rows = score(
        with_benign_runs(runs(["pass"] * 5), "fail"),
        with_benign_runs(runs(["pass"] * 5), "pass"),
        PLANTED_DEFECTS + BENIGN_CONTROLS,
    )

    assert rows[DETECTION].compared == 0
    assert (rows[BENIGN].compared, rows[BENIGN].against) == (1, 0)
    assert rows[BENIGN].outcome is ComparisonOutcome.NOT_JUDGED


def test_run_counts_and_baseline_runs_come_from_the_caller() -> None:
    three_runs = RunRepetitions(planted=3, baseline=(0, 1, 2))
    failing_first_three = ["fail", "fail", "fail", "pass", "pass"]

    rows = score(runs(failing_first_three), runs(["pass"] * 5), repetitions=three_runs)

    assert rows[DETECTION].compared == 1
