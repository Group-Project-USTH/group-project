from collections import defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from maintainability_lens.evaluation.evaluation_scores import group_findings
from maintainability_lens.evaluation.evidence_checks import does_evidence_hold
from maintainability_lens.evaluation.framing_flips import (
    FramingFlips,
    count_framing_flips,
    count_natural_flips,
)
from maintainability_lens.evaluation.paired_comparison import (
    RESAMPLES,
    ComparedRow,
    ComparisonRow,
    Counts,
    Direction,
    compare_counts,
    ratio,
)
from maintainability_lens.evaluation.recorded_findings import (
    RecordedFileFindings,
    keep_latest_records,
)
from maintainability_lens.schemas import Characteristic, Verdict


@dataclass(frozen=True)
class ApproachRuns:
    without_claim: list[RecordedFileFindings]
    with_claim: list[RecordedFileFindings]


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


def count_verdicts(recorded: list[RecordedFileFindings]) -> Counts:
    counts: Counts = defaultdict(float)
    for (_, characteristic), verdicts in group_findings(recorded).items():
        passes = sum(verdict is Verdict.PASS for verdict in verdicts)
        counts["verdicts"] += len(verdicts)
        counts["pass"] += passes
        counts[f"{characteristic} verdicts"] += len(verdicts)
        counts[f"{characteristic} pass"] += passes
        if len(verdicts) > 1:
            counts["repeated pairs"] += 1
            counts["unanimous pairs"] += len(set(verdicts)) == 1
    return counts


def count_file(file_id: str, runs: ApproachRuns, checkout: Path) -> Counts:
    without_claim = keep_latest_records(
        [entry for entry in runs.without_claim if entry.file_id == file_id]
    )
    with_claim = keep_latest_records(
        [entry for entry in runs.with_claim if entry.file_id == file_id]
    )
    counts = count_verdicts(without_claim)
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
