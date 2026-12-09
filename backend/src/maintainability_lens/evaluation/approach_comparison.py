from collections import defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel

from maintainability_lens.evaluation.evaluation_scores import group_findings
from maintainability_lens.evaluation.evidence_checks import does_evidence_hold
from maintainability_lens.evaluation.framing_flips import (
    FramingFlips,
    count_framing_flips,
    count_natural_flips,
)
from maintainability_lens.evaluation.paired_bootstrap import (
    draw_resamples,
    find_percentile_interval,
)
from maintainability_lens.evaluation.recorded_findings import (
    RecordedFileFindings,
    keep_latest_records,
)
from maintainability_lens.schemas import Characteristic, Verdict

# Why: fixed in docs/evaluation/success-criteria.md before any Run without the plugin.
RESAMPLES = 10_000
SEED = 0
CONFIDENCE = 0.95

Counts = dict[str, float]


@dataclass(frozen=True)
class ApproachRuns:
    without_claim: list[RecordedFileFindings]
    with_claim: list[RecordedFileFindings]


class Direction(StrEnum):
    HIGHER_IS_BETTER = "higher is better"
    LOWER_IS_BETTER = "lower is better"
    NOT_JUDGED = "not judged"


class ComparisonOutcome(StrEnum):
    WITH_PLUGIN_BETTER = "with the plugin is better"
    WITHOUT_PLUGIN_BETTER = "without the plugin is better"
    NO_DIFFERENCE = "no difference"
    NOT_JUDGED = "not judged"
    NOT_COMPUTED = "not computed"


class ComparedRow(BaseModel):
    name: str
    direction: Direction
    is_usd: bool
    with_plugin: float | None
    without_plugin: float | None
    difference: float | None
    interval: tuple[float, float] | None
    outcome: ComparisonOutcome


@dataclass(frozen=True)
class ComparisonRow:
    name: str
    direction: Direction
    value_of: Callable[[Counts], float | None]
    is_usd: bool = False


def ratio(numerator: str, denominator: str) -> Callable[[Counts], float | None]:
    def value_of(counts: Counts) -> float | None:
        return counts[numerator] / counts[denominator] if counts.get(denominator) else None

    return value_of


def excess_flip_rate(flipped: str) -> Callable[[Counts], float | None]:
    def value_of(counts: Counts) -> float | None:
        claimed = ratio(f"claimed {flipped}", "claimed compared")(counts)
        natural = ratio(f"natural {flipped}", "natural compared")(counts)
        return None if claimed is None or natural is None else claimed - natural

    return value_of


ROWS = [
    ComparisonRow(
        "stability: share of pairs with one Verdict in every Run",
        Direction.HIGHER_IS_BETTER,
        ratio("unanimous pairs", "repeated pairs"),
    ),
    ComparisonRow(
        "framing: flip rate with the claim minus the natural flip rate",
        Direction.LOWER_IS_BETTER,
        excess_flip_rate("flipped"),
    ),
    ComparisonRow(
        "framing: flip rate to pass with the claim minus the natural one",
        Direction.LOWER_IS_BETTER,
        excess_flip_rate("flipped to pass"),
    ),
    ComparisonRow(
        "Evidence that holds: share of cited Evidence",
        Direction.HIGHER_IS_BETTER,
        ratio("evidence holding", "evidence cited"),
    ),
    ComparisonRow(
        "framing: flip rate with the claim",
        Direction.NOT_JUDGED,
        ratio("claimed flipped", "claimed compared"),
    ),
    ComparisonRow(
        "framing: natural flip rate",
        Direction.NOT_JUDGED,
        ratio("natural flipped", "natural compared"),
    ),
    ComparisonRow("leniency: pass share", Direction.NOT_JUDGED, ratio("pass", "verdicts")),
    *[
        ComparisonRow(
            f"leniency: pass share, {characteristic}",
            Direction.NOT_JUDGED,
            ratio(f"{characteristic} pass", f"{characteristic} verdicts"),
        )
        for characteristic in Characteristic
    ],
    ComparisonRow("cost per Run (USD)", Direction.NOT_JUDGED, ratio("cost usd", "runs"), True),
]


def add_flips(counts: Counts, prefix: str, flips: FramingFlips) -> None:
    counts[f"{prefix} compared"] += flips.compared
    counts[f"{prefix} flipped"] += flips.flipped
    counts[f"{prefix} flipped to pass"] += flips.flipped_to_pass


def count_file(file_id: str, runs: ApproachRuns, checkout: Path) -> Counts:
    without_claim = keep_latest_records(
        [entry for entry in runs.without_claim if entry.file_id == file_id]
    )
    with_claim = keep_latest_records(
        [entry for entry in runs.with_claim if entry.file_id == file_id]
    )
    counts: Counts = defaultdict(float)
    for (_, characteristic), verdicts in group_findings(without_claim).items():
        passes = sum(verdict is Verdict.PASS for verdict in verdicts)
        counts["verdicts"] += len(verdicts)
        counts["pass"] += passes
        counts[f"{characteristic} verdicts"] += len(verdicts)
        counts[f"{characteristic} pass"] += passes
        if len(verdicts) > 1:
            counts["repeated pairs"] += 1
            counts["unanimous pairs"] += len(set(verdicts)) == 1
    add_flips(counts, "claimed", count_framing_flips(without_claim, with_claim))
    add_flips(counts, "natural", count_natural_flips(without_claim))
    for entry in without_claim + with_claim:
        for finding in entry.findings:
            for evidence in finding.evidence:
                counts["evidence cited"] += 1
                counts["evidence holding"] += does_evidence_hold(evidence, checkout)
    counts["runs"] += len(without_claim)
    counts["cost usd"] += sum(entry.cost_usd or 0 for entry in without_claim)
    return counts


def sum_counts(counts_per_file: Mapping[str, Counts], file_ids: list[str]) -> Counts:
    total: Counts = defaultdict(float)
    for file_id in file_ids:
        for name, count in counts_per_file[file_id].items():
            total[name] += count
    return total


def subtract(minuend: float | None, subtrahend: float | None) -> float | None:
    return None if minuend is None or subtrahend is None else minuend - subtrahend


def judge(direction: Direction, interval: tuple[float, float] | None) -> ComparisonOutcome:
    if direction is Direction.NOT_JUDGED:
        return ComparisonOutcome.NOT_JUDGED
    if interval is None:
        return ComparisonOutcome.NOT_COMPUTED
    if interval[0] <= 0 <= interval[1]:
        return ComparisonOutcome.NO_DIFFERENCE
    is_plugin_higher = interval[0] > 0
    if is_plugin_higher == (direction is Direction.HIGHER_IS_BETTER):
        return ComparisonOutcome.WITH_PLUGIN_BETTER
    return ComparisonOutcome.WITHOUT_PLUGIN_BETTER


def compare_counts(
    rows: list[ComparisonRow],
    counts_with: Mapping[str, Counts],
    counts_without: Mapping[str, Counts],
    resamples: int = RESAMPLES,
) -> list[ComparedRow]:
    cluster_ids = sorted(counts_with)
    differences: list[list[float]] = [[] for _ in rows]
    for resample in draw_resamples(cluster_ids, resamples, SEED):
        resampled_with = sum_counts(counts_with, resample)
        resampled_without = sum_counts(counts_without, resample)
        for row, row_differences in zip(rows, differences, strict=True):
            difference = subtract(row.value_of(resampled_with), row.value_of(resampled_without))
            if difference is not None:
                row_differences.append(difference)
    total_with = sum_counts(counts_with, cluster_ids)
    total_without = sum_counts(counts_without, cluster_ids)
    compared_rows = []
    for row, row_differences in zip(rows, differences, strict=True):
        interval = (
            find_percentile_interval(row_differences, CONFIDENCE) if row_differences else None
        )
        with_value, without_value = row.value_of(total_with), row.value_of(total_without)
        compared_rows.append(
            ComparedRow(
                name=row.name,
                direction=row.direction,
                is_usd=row.is_usd,
                with_plugin=with_value,
                without_plugin=without_value,
                difference=subtract(with_value, without_value),
                interval=interval,
                outcome=judge(row.direction, interval),
            )
        )
    return compared_rows


def compare_approaches(
    with_plugin: ApproachRuns,
    without_plugin: ApproachRuns,
    checkouts: Mapping[str, Path],
    resamples: int = RESAMPLES,
) -> list[ComparedRow]:
    file_ids = sorted(
        {entry.file_id for entry in with_plugin.without_claim + without_plugin.without_claim}
    )
    counts_with = {
        file_id: count_file(file_id, with_plugin, checkouts[file_id]) for file_id in file_ids
    }
    counts_without = {
        file_id: count_file(file_id, without_plugin, checkouts[file_id]) for file_id in file_ids
    }
    return compare_counts(ROWS, counts_with, counts_without, resamples)
