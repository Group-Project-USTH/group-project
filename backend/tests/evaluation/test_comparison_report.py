from maintainability_lens.evaluation import (
    Approach,
    ComparedRow,
    ComparisonOutcome,
    format_comparison_report,
    format_planted_defect_report,
)
from maintainability_lens.evaluation.paired_comparison import Direction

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
