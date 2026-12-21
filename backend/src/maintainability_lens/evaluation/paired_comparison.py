from collections import defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel

from maintainability_lens.evaluation.paired_bootstrap import (
    draw_resamples,
    find_percentile_interval,
)
from maintainability_lens.evaluation.paired_permutation import (
    ROUNDING_TOLERANCE,
    adjust_by_holm,
    draw_swaps,
    find_permutation_p_value,
)

# Why: fixed in docs/evaluation/success-criteria.md before any Run without the plugin.
RESAMPLES = 10_000
SEED = 0
CONFIDENCE = 0.95
# Why: fixed in docs/evaluation/planted-defects.md, "Changed on 2026-12-17".
SIGNIFICANCE_LEVEL = 0.05

Counts = dict[str, float]


class Direction(StrEnum):
    HIGHER_IS_BETTER = "higher is better"
    LOWER_IS_BETTER = "lower is better"
    NOT_JUDGED = "not judged"


class ComparisonOutcome(StrEnum):
    COMPARED_BETTER = "compared is better"
    AGAINST_BETTER = "against is better"
    NO_DIFFERENCE = "no difference"
    NOT_JUDGED = "not judged"
    NOT_COMPUTED = "not computed"
    GUARD_HOLDS = "guard holds"
    GUARD_DOES_NOT_HOLD = "guard does not hold"


class DecisionRule(StrEnum):
    BOOTSTRAP_INTERVAL = "the bootstrap interval excludes zero"
    SIGN_FLIP_HOLM = (
        "the sign-flip p-value is below 0.05: as it is on the primary row, Holm-adjusted across "
        "the other judged rows"
    )


class ComparedRow(BaseModel):
    name: str
    direction: Direction
    is_usd: bool
    compared: float | None
    against: float | None
    difference: float | None
    interval: tuple[float, float] | None
    p_value: float | None = None
    adjusted_p_value: float | None = None
    outcome: ComparisonOutcome


@dataclass(frozen=True)
class ComparisonRow:
    name: str
    direction: Direction
    value_of: Callable[[Counts], float | None]
    is_usd: bool = False
    is_primary: bool = False
    guard_margin: float | None = None


def ratio(numerator: str, denominator: str) -> Callable[[Counts], float | None]:
    def value_of(counts: Counts) -> float | None:
        return counts[numerator] / counts[denominator] if counts.get(denominator) else None

    return value_of


def sum_counts(counts_per_file: Mapping[str, Counts], file_ids: list[str]) -> Counts:
    total: Counts = defaultdict(float)
    for file_id in file_ids:
        for name, count in counts_per_file[file_id].items():
            total[name] += count
    return total


def subtract(minuend: float | None, subtrahend: float | None) -> float | None:
    return None if minuend is None or subtrahend is None else minuend - subtrahend


def judge_by_interval(
    direction: Direction, interval: tuple[float, float] | None
) -> ComparisonOutcome:
    if direction is Direction.NOT_JUDGED:
        return ComparisonOutcome.NOT_JUDGED
    if interval is None:
        return ComparisonOutcome.NOT_COMPUTED
    if interval[0] <= 0 <= interval[1]:
        return ComparisonOutcome.NO_DIFFERENCE
    return judge_by_sign(direction, interval[0])


def judge_by_p_value(
    direction: Direction, difference: float | None, adjusted_p_value: float | None
) -> ComparisonOutcome:
    if direction is Direction.NOT_JUDGED:
        return ComparisonOutcome.NOT_JUDGED
    if difference is None or adjusted_p_value is None:
        return ComparisonOutcome.NOT_COMPUTED
    if adjusted_p_value >= SIGNIFICANCE_LEVEL:
        return ComparisonOutcome.NO_DIFFERENCE
    return judge_by_sign(direction, difference)


def judge_guard(interval: tuple[float, float] | None, margin: float) -> ComparisonOutcome:
    if interval is None:
        return ComparisonOutcome.NOT_COMPUTED
    if interval[0] + margin > ROUNDING_TOLERANCE:
        return ComparisonOutcome.GUARD_HOLDS
    return ComparisonOutcome.GUARD_DOES_NOT_HOLD


def judge_by_sign(direction: Direction, difference: float) -> ComparisonOutcome:
    is_compared_higher = difference > 0
    if is_compared_higher == (direction is Direction.HIGHER_IS_BETTER):
        return ComparisonOutcome.COMPARED_BETTER
    return ComparisonOutcome.AGAINST_BETTER


def find_differences(
    rows: list[ComparisonRow], counts_compared: Counts, counts_against: Counts
) -> list[float | None]:
    return [subtract(row.value_of(counts_compared), row.value_of(counts_against)) for row in rows]


def find_intervals(
    rows: list[ComparisonRow],
    counts_compared: Mapping[str, Counts],
    counts_against: Mapping[str, Counts],
    resamples: int,
) -> list[tuple[float, float] | None]:
    differences: list[list[float]] = [[] for _ in rows]
    for resample in draw_resamples(sorted(counts_compared), resamples, SEED):
        resampled = find_differences(
            rows, sum_counts(counts_compared, resample), sum_counts(counts_against, resample)
        )
        for row_differences, difference in zip(differences, resampled, strict=True):
            if difference is not None:
                row_differences.append(difference)
    return [
        find_percentile_interval(row_differences, CONFIDENCE) if row_differences else None
        for row_differences in differences
    ]


def find_p_values(
    rows: list[ComparisonRow],
    counts_compared: Mapping[str, Counts],
    counts_against: Mapping[str, Counts],
    permutations: int,
) -> list[float | None]:
    file_ids = sorted(counts_compared)
    observed = find_differences(
        rows, sum_counts(counts_compared, file_ids), sum_counts(counts_against, file_ids)
    )
    permuted: list[list[float]] = [[] for _ in rows]
    for swapped in draw_swaps(file_ids, permutations, SEED):
        compared_side = {
            file_id: (counts_against if file_id in swapped else counts_compared)[file_id]
            for file_id in file_ids
        }
        against_side = {
            file_id: (counts_compared if file_id in swapped else counts_against)[file_id]
            for file_id in file_ids
        }
        swapped_differences = find_differences(
            rows, sum_counts(compared_side, file_ids), sum_counts(against_side, file_ids)
        )
        for row_permuted, difference in zip(permuted, swapped_differences, strict=True):
            if difference is not None:
                row_permuted.append(difference)
    return [
        None
        if difference is None or not row_permuted
        else find_permutation_p_value(difference, row_permuted)
        for difference, row_permuted in zip(observed, permuted, strict=True)
    ]


def adjust_judged_p_values(
    rows: list[ComparisonRow], p_values: list[float | None]
) -> list[float | None]:
    adjusted: list[float | None] = [
        p_value if row.is_primary else None for row, p_value in zip(rows, p_values, strict=True)
    ]
    secondary = [
        (position, p_value)
        for position, (row, p_value) in enumerate(zip(rows, p_values, strict=True))
        if row.direction is not Direction.NOT_JUDGED
        and not row.is_primary
        and row.guard_margin is None
        and p_value is not None
    ]
    holm_adjusted = adjust_by_holm([p_value for _, p_value in secondary])
    for (position, _), adjusted_p_value in zip(secondary, holm_adjusted, strict=True):
        adjusted[position] = adjusted_p_value
    return adjusted


def compare_counts(
    rows: list[ComparisonRow],
    counts_compared: Mapping[str, Counts],
    counts_against: Mapping[str, Counts],
    resamples: int = RESAMPLES,
    decision_rule: DecisionRule = DecisionRule.BOOTSTRAP_INTERVAL,
) -> list[ComparedRow]:
    file_ids = sorted(counts_compared)
    total_compared = sum_counts(counts_compared, file_ids)
    total_against = sum_counts(counts_against, file_ids)
    intervals = find_intervals(rows, counts_compared, counts_against, resamples)
    p_values = find_p_values(rows, counts_compared, counts_against, resamples)
    adjusted_p_values = adjust_judged_p_values(rows, p_values)
    compared_rows = []
    for row, interval, p_value, adjusted_p_value in zip(
        rows, intervals, p_values, adjusted_p_values, strict=True
    ):
        compared_value, against_value = row.value_of(total_compared), row.value_of(total_against)
        difference = subtract(compared_value, against_value)
        if row.guard_margin is not None:
            outcome = judge_guard(interval, row.guard_margin)
        elif decision_rule is DecisionRule.SIGN_FLIP_HOLM:
            outcome = judge_by_p_value(row.direction, difference, adjusted_p_value)
        else:
            outcome = judge_by_interval(row.direction, interval)
        compared_rows.append(
            ComparedRow(
                name=row.name,
                direction=row.direction,
                is_usd=row.is_usd,
                compared=compared_value,
                against=against_value,
                difference=difference,
                interval=interval,
                p_value=p_value,
                adjusted_p_value=adjusted_p_value,
                outcome=outcome,
            )
        )
    return compared_rows
