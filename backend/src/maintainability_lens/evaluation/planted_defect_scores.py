from collections import defaultdict
from dataclasses import dataclass

from maintainability_lens.evaluation.approach_comparison import count_verdicts
from maintainability_lens.evaluation.paired_comparison import (
    RESAMPLES,
    ComparedRow,
    Counts,
    DecisionRule,
    compare_counts,
    sum_counts,
)
from maintainability_lens.evaluation.planted_defect_rows import (
    ALL,
    BENIGN,
    GOOD_WITHOUT_PLUGIN,
    GOOD_WITHOUT_PLUGIN_KINDS,
    MEASURED,
    NOT_MEASURED,
    STATE_AND_DEPENDENCY,
    STATE_AND_DEPENDENCY_KINDS,
    TARGETED,
    TARGETED_KINDS,
    JudgedRows,
    list_original_rows,
    list_planted_rows,
)
from maintainability_lens.evaluation.planted_defect_set import (
    PlantedDefect,
    PlantedLines,
)
from maintainability_lens.evaluation.recorded_findings import (
    RecordedFileFindings,
    keep_latest_records,
)
from maintainability_lens.schemas import Characteristic, Finding, Verdict


@dataclass(frozen=True)
class RunRepetitions:
    # Why: the defaults were fixed in docs/evaluation/planted-defects.md for the first and fresh
    # sets; docs/evaluation/held-out-study.md fixes 3 Runs, all of them the baseline.
    planted: int = 5
    baseline: tuple[int, ...] = (3, 4)


@dataclass(frozen=True)
class PlantedDefectRuns:
    planted: list[RecordedFileFindings]
    originals: list[RecordedFileFindings]


def scopes_of(planted_defect: PlantedDefect) -> list[str]:
    if planted_defect.spec.is_benign:
        return [BENIGN, f"kind {planted_defect.kind}"]
    group = NOT_MEASURED if planted_defect.spec.measured_as is None else MEASURED
    targeted = [TARGETED] if planted_defect.kind in TARGETED_KINDS else []
    state_and_dependency = (
        [STATE_AND_DEPENDENCY] if planted_defect.kind in STATE_AND_DEPENDENCY_KINDS else []
    )
    good_without_plugin = (
        [GOOD_WITHOUT_PLUGIN] if planted_defect.kind in GOOD_WITHOUT_PLUGIN_KINDS else []
    )
    return [
        ALL,
        group,
        *targeted,
        *state_and_dependency,
        *good_without_plugin,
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


def count_planted_defect(
    planted_defect: PlantedDefect, runs: PlantedDefectRuns, repetitions: RunRepetitions
) -> Counts:
    planted = keep_latest_records(
        [
            entry
            for entry in runs.planted
            if entry.file_id == planted_defect.planted_id and entry.repetition < repetitions.planted
        ]
    )
    baseline = keep_latest_records(
        [
            entry
            for entry in runs.originals
            if entry.file_id == planted_defect.file_id and entry.repetition in repetitions.baseline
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
    tally["planted runs"] = repetitions.planted
    tally["planted collateral verdicts"] = repetitions.planted * len(collateral)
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
    planted_defects: list[PlantedDefect],
    runs: PlantedDefectRuns,
    repetitions: RunRepetitions = RunRepetitions(),
) -> dict[str, Counts]:
    counts_per_planted_defect = {
        planted_defect.planted_id: count_planted_defect(planted_defect, runs, repetitions)
        for planted_defect in planted_defects
    }
    planted_ids_per_original: dict[str, list[str]] = defaultdict(list)
    for planted_defect in planted_defects:
        planted_ids_per_original[planted_defect.file_id].append(planted_defect.planted_id)
    return {
        file_id: sum_counts(counts_per_planted_defect, planted_ids)
        for file_id, planted_ids in planted_ids_per_original.items()
    }


def count_verdicts_per_original(file_ids: list[str], runs: PlantedDefectRuns) -> dict[str, Counts]:
    return {
        file_id: count_verdicts([entry for entry in runs.originals if entry.file_id == file_id])
        for file_id in file_ids
    }


def score_planted_defects(
    planted_defects: list[PlantedDefect],
    compared: PlantedDefectRuns,
    against: PlantedDefectRuns,
    resamples: int = RESAMPLES,
    repetitions: RunRepetitions = RunRepetitions(),
    judged_rows: JudgedRows = JudgedRows.EARLIER_STUDIES,
) -> list[ComparedRow]:
    original_ids = sorted({entry.file_id for entry in compared.originals + against.originals})
    return [
        *compare_counts(
            list_planted_rows(judged_rows),
            count_originals(planted_defects, compared, repetitions),
            count_originals(planted_defects, against, repetitions),
            resamples,
            DecisionRule.SIGN_FLIP_HOLM,
        ),
        *compare_counts(
            list_original_rows(judged_rows),
            count_verdicts_per_original(original_ids, compared),
            count_verdicts_per_original(original_ids, against),
            resamples,
        ),
    ]
