from maintainability_lens.evaluation import (
    Approach,
    ComparedRow,
    ComparisonOutcome,
    format_comparison_report,
    format_planted_defect_report,
)
from maintainability_lens.evaluation.paired_comparison import Direction
from maintainability_lens.evaluation.planted_defect_rows import (
    DETECTION_ROW,
    PASS_SHARE_GUARD_ROW,
)

ROW = ComparedRow(
    name="detection",
    direction=Direction.HIGHER_IS_BETTER,
    is_usd=False,
    compared=0.7,
    against=0.6,
    difference=0.1,
    interval=(-0.01, 0.2),
    p_value=0.0123,
    adjusted_p_value=0.0492,
    outcome=ComparisonOutcome.COMPARED_BETTER,
)
APPROACHES = (Approach.CLAUDE_CODE_SKILL, Approach.CLAUDE_CODE_WITHOUT_PLUGIN)


def test_the_planted_defect_report_shows_both_p_values_and_judges_by_the_holm_adjusted_one() -> (
    None
):
    report = format_planted_defect_report([ROW], 28, 19, APPROACHES)

    assert "as it is on the primary row, Holm-adjusted across the other judged rows" in report
    assert "| 0.012 | 0.049 | with the plugin is better |" in report


def test_the_comparison_report_keeps_judging_by_the_bootstrap_interval() -> None:
    report = format_comparison_report([ROW], 30)

    assert "better only if the bootstrap interval excludes zero" in report
    assert "0.049" not in report


def test_the_planted_defect_report_says_nothing_of_a_guard_it_was_not_given() -> None:
    report = format_planted_defect_report([ROW], 28, 19, APPROACHES)

    assert "Guard" not in report and "Claim" not in report
    assert report.endswith("| with the plugin is better |")


def guarded_rows(
    primary_outcome: ComparisonOutcome, guard_outcome: ComparisonOutcome, lower_end: float
) -> list[ComparedRow]:
    return [
        ROW.model_copy(update={"name": DETECTION_ROW.name, "outcome": primary_outcome}),
        ROW.model_copy(
            update={
                "name": PASS_SHARE_GUARD_ROW.name,
                "compared": 0.92,
                "against": 1.0,
                "difference": -0.08,
                "interval": (lower_end, -0.065),
                "p_value": 0.02,
                "adjusted_p_value": None,
                "outcome": guard_outcome,
            }
        ),
    ]


def test_the_report_says_the_plugin_is_better_when_the_primary_row_and_the_guard_agree() -> None:
    rows = guarded_rows(ComparisonOutcome.COMPARED_BETTER, ComparisonOutcome.GUARD_HOLDS, -0.095)

    report = format_planted_defect_report(rows, 60, 60, APPROACHES)

    assert report.endswith(
        "| guard holds |\n\n"
        "Guard: pass share on the originals, with the plugin minus without the plugin: -8.0 pt, "
        "interval -9.5 pt to -6.5 pt; it holds if the lower end is above -10.0 pt: guard holds.\n"
        "Claim: with the plugin is better only if the primary row is a difference in its favour "
        "and the guard holds. Primary row: with the plugin is better; guard: guard holds. So "
        "with the plugin is better."
    )


def test_the_report_withholds_the_claim_when_the_guard_does_not_hold() -> None:
    rows = guarded_rows(
        ComparisonOutcome.COMPARED_BETTER, ComparisonOutcome.GUARD_DOES_NOT_HOLD, -0.105
    )

    report = format_planted_defect_report(rows, 60, 60, APPROACHES)

    assert "interval -10.5 pt to -6.5 pt; it holds if the lower end is above -10.0 pt" in report
    assert report.endswith(
        "Primary row: with the plugin is better; guard: guard does not hold. So with the plugin "
        "is not shown better."
    )
