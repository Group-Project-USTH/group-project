from pathlib import Path

import pytest

from maintainability_lens.evaluation import (
    Approach,
    ComparisonOutcome,
    JudgedRows,
    PlantedDefect,
    PlantedDefectKind,
    PlantedDefectRuns,
    PlantedLines,
    RecordedFileFindings,
    RunRepetitions,
    score_planted_defects,
)
from maintainability_lens.evaluation.paired_comparison import Direction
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
    judged_rows: JudgedRows = JudgedRows.EARLIER_STUDIES,
) -> dict:
    rows = score_planted_defects(
        planted_defects,
        with_plugin,
        without_plugin,
        resamples=1000,
        repetitions=repetitions,
        judged_rows=judged_rows,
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


TARGETED = (
    "detection, targeted kinds: fail share on the primary Characteristic, planted minus baseline"
)
MEASURED = (
    "detection, measured kinds: fail share on the primary Characteristic, planted minus baseline"
)
NOT_MEASURED = (
    "detection, not-measured kinds: fail share on the primary Characteristic, planted minus "
    "baseline"
)
GOOD_WITHOUT_PLUGIN = (
    "detection, kinds Claude Code was good at without the plugin: fail share on the primary "
    "Characteristic, planted minus baseline"
)
GUARD = (
    "guard: pass share on the originals, holds if the lower end of its interval is above -10.0 pt"
)
TARGETED_AND_NOT = [
    PlantedDefect(
        planted_id=f"P{number:02d}",
        file_id=f"F{number:02d}",
        kind=kind,
        patch=Path(f"P{number:02d}.patch"),
        planted_lines=[PlantedLines(file="app.py", line_start=10, line_end=50)],
    )
    for number, kind in enumerate(
        [PlantedDefectKind.LONG_FUNCTION] * 4
        + [PlantedDefectKind.HARD_WIRED_DEPENDENCY] * 4
        + [PlantedDefectKind.MEANINGLESS_NAMES] * 4,
        start=1,
    )
]


def runs_failing_every_characteristic_on(
    failing_planted_ids: set[str], planted_defects: list[PlantedDefect] = TARGETED_AND_NOT
) -> PlantedDefectRuns:
    return PlantedDefectRuns(
        planted=[
            recorded(
                planted_defect.planted_id, repetition, "fail", also_failing=tuple(Characteristic)
            )
            if planted_defect.planted_id in failing_planted_ids
            else recorded(planted_defect.planted_id, repetition, "pass")
            for planted_defect in planted_defects
            for repetition in range(5)
        ],
        originals=[
            recorded(planted_defect.file_id, repetition, "pass")
            for planted_defect in planted_defects
            for repetition in range(5)
        ],
    )


def test_the_targeted_kinds_row_counts_the_kinds_a_measure_covers_and_no_other() -> None:
    long_functions_and_hard_wired_dependencies = {f"P{number:02d}" for number in range(1, 9)}

    rows = score(
        runs_failing_every_characteristic_on(long_functions_and_hard_wired_dependencies),
        runs_failing_every_characteristic_on(set()),
        TARGETED_AND_NOT,
        judged_rows=JudgedRows.TARGETED_KINDS_AND_GUARD,
    )

    assert (rows[TARGETED].compared, rows[TARGETED].against) == (1, 0)
    assert rows[TARGETED].direction is Direction.HIGHER_IS_BETTER
    assert rows[DETECTION].compared == pytest.approx(8 / 12)
    assert rows[MEASURED].compared == 1
    assert rows[NOT_MEASURED].compared == 0.5


def test_the_targeted_row_joins_the_holm_family_of_the_secondary_rows() -> None:
    earlier = score(runs(["fail"] * 5), runs(["pass"] * 5))
    with_targeted = score(
        runs(["fail"] * 5), runs(["pass"] * 5), judged_rows=JudgedRows.TARGETED_KINDS_AND_GUARD
    )

    p_value = earlier[POINTING].p_value
    assert p_value is not None and p_value < 0.25
    assert earlier[POINTING].adjusted_p_value == pytest.approx(3 * p_value)
    assert with_targeted[POINTING].adjusted_p_value == pytest.approx(4 * p_value)
    assert with_targeted[TARGETED].adjusted_p_value == pytest.approx(4 * p_value)
    assert with_targeted[DETECTION].adjusted_p_value == earlier[DETECTION].p_value


def test_without_the_flag_the_rows_are_the_earlier_studies_rows_unchanged() -> None:
    some_fails_on_the_originals = ["fail", "pass", "fail", "pass", "pass"]
    earlier = score(runs(["fail"] * 5, some_fails_on_the_originals), runs(["pass"] * 5))
    with_new_rows = score(
        runs(["fail"] * 5, some_fails_on_the_originals),
        runs(["pass"] * 5),
        judged_rows=JudgedRows.TARGETED_KINDS_AND_GUARD,
    )

    new_names = (TARGETED, GOOD_WITHOUT_PLUGIN, GUARD)
    assert not any(name in earlier for name in new_names)
    assert [name for name in with_new_rows if name not in new_names] == list(earlier)
    for name, row in earlier.items():
        new_row = with_new_rows[name]
        assert (new_row.compared, new_row.against, new_row.interval, new_row.p_value) == (
            row.compared,
            row.against,
            row.interval,
            row.p_value,
        )


def test_the_guard_holds_when_the_pass_share_on_the_originals_is_8_pt_lower() -> None:
    two_fails_in_25_verdicts = ["fail", "fail", "pass", "pass", "pass"]

    rows = score(
        runs(["fail"] * 5, two_fails_in_25_verdicts),
        runs(["pass"] * 5),
        judged_rows=JudgedRows.TARGETED_KINDS_AND_GUARD,
    )

    guard = rows[GUARD]
    assert (guard.compared, guard.against) == (pytest.approx(0.92), 1)
    assert guard.interval == pytest.approx((-0.08, -0.08))
    assert guard.adjusted_p_value is None
    assert guard.outcome is ComparisonOutcome.GUARD_HOLDS


def test_the_guard_does_not_hold_when_the_pass_share_on_the_originals_is_12_pt_lower() -> None:
    three_fails_in_25_verdicts = ["fail", "fail", "fail", "pass", "pass"]

    rows = score(
        runs(["fail"] * 5, three_fails_in_25_verdicts),
        runs(["pass"] * 5),
        judged_rows=JudgedRows.TARGETED_KINDS_AND_GUARD,
    )

    guard = rows[GUARD]
    assert guard.compared == pytest.approx(0.88)
    assert guard.interval == pytest.approx((-0.12, -0.12))
    assert guard.outcome is ComparisonOutcome.GUARD_DOES_NOT_HOLD
    assert rows[DETECTION].outcome is ComparisonOutcome.COMPARED_BETTER


GOOD_AND_NOT = [
    PlantedDefect(
        planted_id=f"P{number:02d}",
        file_id=f"F{number:02d}",
        kind=kind,
        patch=Path(f"P{number:02d}.patch"),
        planted_lines=[PlantedLines(file="app.py", line_start=10, line_end=50)],
    )
    for number, kind in enumerate(
        [PlantedDefectKind.MEANINGLESS_NAMES] * 4
        + [PlantedDefectKind.LONG_FUNCTION] * 4
        + [PlantedDefectKind.HUB] * 4,
        start=1,
    )
]


def test_the_kinds_claude_code_was_good_at_are_reported_but_not_judged() -> None:
    meaningless_names_and_two_hubs = {"P01", "P02", "P03", "P04", "P09", "P10"}

    rows = score(
        runs_failing_every_characteristic_on(meaningless_names_and_two_hubs, GOOD_AND_NOT),
        runs_failing_every_characteristic_on(set(), GOOD_AND_NOT),
        GOOD_AND_NOT,
        judged_rows=JudgedRows.TARGETED_KINDS_AND_GUARD,
    )

    good = rows[GOOD_WITHOUT_PLUGIN]
    assert (good.compared, good.against) == (0.75, 0)
    assert good.direction is Direction.NOT_JUDGED
    assert good.adjusted_p_value is None
    assert good.outcome is ComparisonOutcome.NOT_JUDGED
    assert rows[TARGETED].compared == 0.25
    assert rows[DETECTION].compared == 0.5


STATE_AND_DEPENDENCY = (
    "detection, module state and hard-wired dependency kinds: fail share on the primary "
    "Characteristic, planted minus baseline"
)
STATE_DEPENDENCY_AND_BRANCHING = [
    PlantedDefect(
        planted_id=f"P{number:02d}",
        file_id=f"F{number:02d}",
        kind=kind,
        patch=Path(f"P{number:02d}.patch"),
        planted_lines=[PlantedLines(file="app.py", line_start=10, line_end=50)],
    )
    for number, kind in enumerate(
        [PlantedDefectKind.MUTABLE_MODULE_STATE] * 6
        + [PlantedDefectKind.HARD_WIRED_DEPENDENCY] * 2
        + [PlantedDefectKind.TANGLED_BRANCHING] * 4,
        start=1,
    )
]


def score_the_state_and_dependency_claim(failing_planted_ids: set[str]) -> dict:
    return score(
        runs_failing_every_characteristic_on(failing_planted_ids, STATE_DEPENDENCY_AND_BRANCHING),
        runs_failing_every_characteristic_on(set(), STATE_DEPENDENCY_AND_BRANCHING),
        STATE_DEPENDENCY_AND_BRANCHING,
        judged_rows=JudgedRows.STATE_AND_DEPENDENCY_CLAIM,
    )


def test_the_narrow_claim_leaves_out_the_other_testability_kind() -> None:
    module_state_kinds = {f"P{number:02d}" for number in range(1, 7)}

    rows = score_the_state_and_dependency_claim(module_state_kinds)

    assert (rows[STATE_AND_DEPENDENCY].compared, rows[STATE_AND_DEPENDENCY].against) == (0.75, 0)
    assert rows[DETECTION].compared == 0.5


def test_the_narrow_claim_judges_only_its_own_row_and_the_guard() -> None:
    every_planted_id = {f"P{number:02d}" for number in range(1, 13)}

    rows = score_the_state_and_dependency_claim(every_planted_id)

    judged = {name for name, row in rows.items() if row.outcome is not ComparisonOutcome.NOT_JUDGED}
    assert judged == {STATE_AND_DEPENDENCY, GUARD}
    primary = rows[STATE_AND_DEPENDENCY]
    assert primary.outcome is ComparisonOutcome.COMPARED_BETTER
    assert primary.adjusted_p_value == primary.p_value
    assert {DETECTION, POINTING, TARGETED, GOOD_WITHOUT_PLUGIN} <= set(rows)
    assert rows[DETECTION].adjusted_p_value is None


def test_the_narrow_claim_needs_a_difference_on_at_least_six_originals() -> None:
    five_of_eight = {f"P{number:02d}" for number in range(1, 6)}
    six_of_eight = five_of_eight | {"P06"}

    on_five = score_the_state_and_dependency_claim(five_of_eight)[STATE_AND_DEPENDENCY]
    on_six = score_the_state_and_dependency_claim(six_of_eight)[STATE_AND_DEPENDENCY]

    assert on_five.outcome is ComparisonOutcome.NO_DIFFERENCE
    assert on_six.outcome is ComparisonOutcome.COMPARED_BETTER
