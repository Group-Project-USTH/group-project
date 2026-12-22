from maintainability_lens.evaluation import ComparedRow, ComparisonOutcome
from maintainability_lens.evaluation.paired_comparison import Direction
from maintainability_lens.evaluation.planted_defect_rows import (
    DETECTION_ROW,
    PASS_SHARE_GUARD_ROW,
    STATE_AND_DEPENDENCY_ROW,
    find_better_claim,
)


def compared_row(name: str, outcome: ComparisonOutcome) -> ComparedRow:
    return ComparedRow(
        name=name,
        direction=Direction.HIGHER_IS_BETTER,
        is_usd=False,
        compared=0.5,
        against=0.3,
        difference=0.2,
        interval=(0.1, 0.3),
        outcome=outcome,
    )


def test_a_primary_row_in_favour_with_the_guard_holding_is_better() -> None:
    claim = find_better_claim(
        [
            compared_row(DETECTION_ROW.name, ComparisonOutcome.COMPARED_BETTER),
            compared_row(PASS_SHARE_GUARD_ROW.name, ComparisonOutcome.GUARD_HOLDS),
        ]
    )

    assert claim is not None and claim.does_guard_hold and claim.is_better


def test_a_primary_row_in_favour_without_the_guard_is_not_better() -> None:
    claim = find_better_claim(
        [
            compared_row(DETECTION_ROW.name, ComparisonOutcome.COMPARED_BETTER),
            compared_row(PASS_SHARE_GUARD_ROW.name, ComparisonOutcome.GUARD_DOES_NOT_HOLD),
        ]
    )

    assert claim is not None and not claim.does_guard_hold and not claim.is_better


def test_a_guard_that_holds_without_a_difference_is_not_better() -> None:
    claim = find_better_claim(
        [
            compared_row(DETECTION_ROW.name, ComparisonOutcome.NO_DIFFERENCE),
            compared_row(PASS_SHARE_GUARD_ROW.name, ComparisonOutcome.GUARD_HOLDS),
        ]
    )

    assert claim is not None and claim.does_guard_hold and not claim.is_better


def test_rows_without_the_guard_make_no_claim() -> None:
    rows = [compared_row(DETECTION_ROW.name, ComparisonOutcome.COMPARED_BETTER)]

    assert find_better_claim(rows) is None


def test_the_narrow_claim_is_decided_by_its_own_row_and_not_by_overall_detection() -> None:
    claim = find_better_claim(
        [
            compared_row(STATE_AND_DEPENDENCY_ROW.name, ComparisonOutcome.NO_DIFFERENCE),
            compared_row(DETECTION_ROW.name, ComparisonOutcome.COMPARED_BETTER),
            compared_row(PASS_SHARE_GUARD_ROW.name, ComparisonOutcome.GUARD_HOLDS),
        ]
    )

    assert claim is not None and not claim.is_better
    assert claim.primary.name == STATE_AND_DEPENDENCY_ROW.name
