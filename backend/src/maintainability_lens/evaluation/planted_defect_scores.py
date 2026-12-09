from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass

from maintainability_lens.evaluation.approach_comparison import (
    RESAMPLES,
    ComparedRow,
    ComparisonRow,
    Counts,
    Direction,
    compare_counts,
    ratio,
    subtract,
    sum_counts,
)
from maintainability_lens.evaluation.planted_defect_set import (
    PlantedDefect,
    PlantedDefectKind,
    PlantedLines,
)
from maintainability_lens.evaluation.recorded_findings import (
    RecordedFileFindings,
    keep_latest_records,
)
from maintainability_lens.schemas import Characteristic, Finding, Verdict

# Why: fixed in docs/evaluation/planted-defects.md before any planted defect was written.
PLANTED_REPETITIONS = 5
BASELINE_REPETITIONS = (3, 4)

ALL = "all"
MEASURED = "measured kinds"
NOT_MEASURED = "not-measured kinds"


@dataclass(frozen=True)
class PlantedDefectRuns:
    planted: list[RecordedFileFindings]
    originals: list[RecordedFileFindings]


def lift(scope: str, fails: str) -> Callable[[Counts], float | None]:
    def value_of(counts: Counts) -> float | None:
        planted = ratio(f"{scope} planted {fails}", f"{scope} planted runs")(counts)
        baseline = ratio(f"{scope} baseline {fails}", f"{scope} baseline runs")(counts)
        return subtract(planted, baseline)

    return value_of


def detection_rows(scope: str, label: str, direction: Direction) -> list[ComparisonRow]:
    return [
        ComparisonRow(
            f"detection{label}: fail share on the primary Characteristic, planted minus baseline",
            direction,
            lift(scope, "fails"),
        ),
        ComparisonRow(
            f"detection that points at the defect{label}: fail share citing the planted lines",
            direction,
            ratio(f"{scope} planted pointing", f"{scope} planted runs"),
        ),
    ]


ROWS = [
    *detection_rows(ALL, "", Direction.HIGHER_IS_BETTER),
    *detection_rows(MEASURED, f", {MEASURED}", Direction.HIGHER_IS_BETTER),
    *detection_rows(NOT_MEASURED, f", {NOT_MEASURED}", Direction.HIGHER_IS_BETTER),
    ComparisonRow(
        "planted: fail share on the primary Characteristic",
        Direction.NOT_JUDGED,
        ratio(f"{ALL} planted fails", f"{ALL} planted runs"),
    ),
    ComparisonRow(
        "baseline: fail share on the primary Characteristic",
        Direction.NOT_JUDGED,
        ratio(f"{ALL} baseline fails", f"{ALL} baseline runs"),
    ),
    ComparisonRow(
        "collateral: fail share elsewhere, planted minus baseline",
        Direction.NOT_JUDGED,
        lambda counts: subtract(
            ratio(f"{ALL} planted collateral fails", f"{ALL} planted collateral verdicts")(counts),
            ratio(f"{ALL} baseline collateral fails", f"{ALL} baseline collateral verdicts")(
                counts
            ),
        ),
    ),
    *[
        row
        for characteristic in Characteristic
        for row in detection_rows(
            f"characteristic {characteristic}", f", {characteristic}", Direction.NOT_JUDGED
        )
    ],
    *[
        row
        for kind in PlantedDefectKind
        for row in detection_rows(f"kind {kind}", f", {kind}", Direction.NOT_JUDGED)
    ],
    ComparisonRow(
        "cost per Run (USD)", Direction.NOT_JUDGED, ratio(f"{ALL} cost usd", f"{ALL} runs"), True
    ),
]


def scopes_of(planted_defect: PlantedDefect) -> list[str]:
    group = NOT_MEASURED if planted_defect.spec.measured_as is None else MEASURED
    return [
        ALL,
        group,
        f"characteristic {planted_defect.spec.primary}",
        f"kind {planted_defect.kind}",
    ]


def find_finding(entry: RecordedFileFindings, characteristic: Characteristic) -> Finding | None:
    return next(
        (finding for finding in entry.findings if finding.characteristic is characteristic), None
    )


def is_fail(entry: RecordedFileFindings, characteristic: Characteristic) -> bool:
    finding = find_finding(entry, characteristic)
    return finding is not None and finding.verdict is Verdict.FAIL


def points_at(finding: Finding, planted_lines: list[PlantedLines]) -> bool:
    return any(
        (evidence.file == lines.file or evidence.file.endswith(f"/{lines.file}"))
        and evidence.line_start <= lines.line_end
        and (evidence.line_end or evidence.line_start) >= lines.line_start
        for evidence in finding.evidence
        for lines in planted_lines
    )


def tally_runs(
    prefix: str,
    entries: list[RecordedFileFindings],
    planted_defect: PlantedDefect,
    collateral: list[Characteristic],
) -> Counts:
    primary = planted_defect.spec.primary
    tally: Counts = defaultdict(float)
    for entry in entries:
        tally[f"{prefix} fails"] += is_fail(entry, primary)
        finding = find_finding(entry, primary)
        tally[f"{prefix} pointing"] += (
            finding is not None
            and finding.verdict is Verdict.FAIL
            and points_at(finding, planted_defect.planted_lines)
        )
        tally[f"{prefix} collateral fails"] += sum(
            is_fail(entry, characteristic) for characteristic in collateral
        )
    return tally


def count_planted_defect(planted_defect: PlantedDefect, runs: PlantedDefectRuns) -> Counts:
    planted = keep_latest_records(
        [
            entry
            for entry in runs.planted
            if entry.file_id == planted_defect.planted_id and entry.repetition < PLANTED_REPETITIONS
        ]
    )
    baseline = keep_latest_records(
        [
            entry
            for entry in runs.originals
            if entry.file_id == planted_defect.file_id and entry.repetition in BASELINE_REPETITIONS
        ]
    )
    spec = planted_defect.spec
    collateral = [
        characteristic
        for characteristic in Characteristic
        if characteristic is not spec.primary and characteristic not in spec.also_expected
    ]
    tally = tally_runs("planted", planted, planted_defect, collateral)
    tally.update(tally_runs("baseline", baseline, planted_defect, collateral))
    tally["planted runs"] = PLANTED_REPETITIONS
    tally["planted collateral verdicts"] = PLANTED_REPETITIONS * len(collateral)
    tally["baseline runs"] = len(baseline)
    tally["baseline collateral verdicts"] = len(baseline) * len(collateral)
    tally["runs"] = len(planted)
    tally["cost usd"] = sum(entry.cost_usd or 0 for entry in planted)
    counts: Counts = defaultdict(float)
    for scope in scopes_of(planted_defect):
        for name, value in tally.items():
            counts[f"{scope} {name}"] += value
    return counts


def count_originals(
    planted_defects: list[PlantedDefect], runs: PlantedDefectRuns
) -> dict[str, Counts]:
    counts_per_planted_defect = {
        planted_defect.planted_id: count_planted_defect(planted_defect, runs)
        for planted_defect in planted_defects
    }
    planted_ids_per_original: dict[str, list[str]] = defaultdict(list)
    for planted_defect in planted_defects:
        planted_ids_per_original[planted_defect.file_id].append(planted_defect.planted_id)
    return {
        file_id: sum_counts(counts_per_planted_defect, planted_ids)
        for file_id, planted_ids in planted_ids_per_original.items()
    }


def score_planted_defects(
    planted_defects: list[PlantedDefect],
    with_plugin: PlantedDefectRuns,
    without_plugin: PlantedDefectRuns,
    resamples: int = RESAMPLES,
) -> list[ComparedRow]:
    return compare_counts(
        ROWS,
        count_originals(planted_defects, with_plugin),
        count_originals(planted_defects, without_plugin),
        resamples,
    )
