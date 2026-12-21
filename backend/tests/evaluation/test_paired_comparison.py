from maintainability_lens.evaluation.paired_comparison import (
    ComparisonOutcome,
    ComparisonRow,
    Counts,
    DecisionRule,
    Direction,
    compare_counts,
    ratio,
)

FAIL_SHARE = ratio("fails", "runs")
ROWS = [
    ComparisonRow("primary", Direction.HIGHER_IS_BETTER, FAIL_SHARE, is_primary=True),
    ComparisonRow("secondary", Direction.HIGHER_IS_BETTER, FAIL_SHARE),
    ComparisonRow("reported", Direction.NOT_JUDGED, FAIL_SHARE),
]


def counts_per_original(fails: list[int]) -> dict[str, Counts]:
    return {
        f"F{number:02d}": {"fails": fail_count, "runs": 5}
        for number, fail_count in enumerate(fails)
    }


def compare(compared_fails: list[int], decision_rule: DecisionRule) -> dict:
    rows = compare_counts(
        ROWS,
        counts_per_original(compared_fails),
        counts_per_original([0] * len(compared_fails)),
        resamples=1000,
        decision_rule=decision_rule,
    )
    return {row.name: row for row in rows}


def test_a_gap_on_four_originals_of_ten_passes_the_bootstrap_but_not_the_sign_flip_test() -> None:
    four_originals_differ = [5] * 4 + [0] * 6

    by_interval = compare(four_originals_differ, DecisionRule.BOOTSTRAP_INTERVAL)
    by_p_value = compare(four_originals_differ, DecisionRule.SIGN_FLIP_HOLM)

    assert by_interval["primary"].outcome is ComparisonOutcome.COMPARED_BETTER
    assert by_p_value["primary"].outcome is ComparisonOutcome.NO_DIFFERENCE


def test_a_gap_on_every_original_is_judged_better_by_the_sign_flip_test() -> None:
    rows = compare([5] * 10, DecisionRule.SIGN_FLIP_HOLM)

    assert rows["primary"].outcome is ComparisonOutcome.COMPARED_BETTER
    assert rows["secondary"].outcome is ComparisonOutcome.COMPARED_BETTER


def test_rows_not_judged_get_a_p_value_but_no_adjusted_one() -> None:
    rows = compare([5] * 10, DecisionRule.SIGN_FLIP_HOLM)

    assert rows["reported"].p_value is not None
    assert rows["reported"].adjusted_p_value is None
    assert rows["reported"].outcome is ComparisonOutcome.NOT_JUDGED


def test_a_guard_row_is_judged_by_its_margin_and_stays_out_of_the_holm_family() -> None:
    guard = ComparisonRow("guard", Direction.HIGHER_IS_BETTER, FAIL_SHARE, guard_margin=0.1)

    rows = {
        row.name: row
        for row in compare_counts(
            [*ROWS, guard],
            counts_per_original([5] * 10),
            counts_per_original([0] * 10),
            resamples=1000,
            decision_rule=DecisionRule.SIGN_FLIP_HOLM,
        )
    }

    assert rows["guard"].interval == (1, 1)
    assert rows["guard"].outcome is ComparisonOutcome.GUARD_HOLDS
    assert rows["guard"].adjusted_p_value is None
    assert rows["secondary"].adjusted_p_value == rows["secondary"].p_value


def test_a_guard_row_does_not_hold_when_its_interval_reaches_below_the_margin() -> None:
    guard = ComparisonRow("guard", Direction.HIGHER_IS_BETTER, FAIL_SHARE, guard_margin=0.1)

    [row] = compare_counts(
        [guard],
        counts_per_original([0] * 9 + [5]),
        counts_per_original([5] * 9 + [5]),
        resamples=1000,
    )

    assert row.outcome is ComparisonOutcome.GUARD_DOES_NOT_HOLD


def test_a_guard_row_whose_lower_end_is_exactly_the_margin_does_not_hold() -> None:
    guard = ComparisonRow("guard", Direction.HIGHER_IS_BETTER, FAIL_SHARE, guard_margin=0.1)
    file_ids = [f"F{number:02d}" for number in range(10)]

    [row] = compare_counts(
        [guard],
        {file_id: {"fails": 4, "runs": 5} for file_id in file_ids},
        {file_id: {"fails": 9, "runs": 10} for file_id in file_ids},
        resamples=1000,
    )

    assert row.outcome is ComparisonOutcome.GUARD_DOES_NOT_HOLD
