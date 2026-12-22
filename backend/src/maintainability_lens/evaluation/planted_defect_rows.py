from collections.abc import Callable
from dataclasses import dataclass, replace
from enum import StrEnum

from maintainability_lens.evaluation.paired_comparison import (
    ComparedRow,
    ComparisonOutcome,
    ComparisonRow,
    Counts,
    Direction,
    ratio,
    subtract,
)
from maintainability_lens.evaluation.planted_defect_set import (
    PLANTED_DEFECT_KINDS,
    PlantedDefectKind,
)
from maintainability_lens.schemas import Characteristic

ALL = "all"
MEASURED = "measured kinds"
NOT_MEASURED = "not-measured kinds"
BENIGN = "benign controls"
TARGETED = "targeted kinds"
# Why: fixed in docs/evaluation/light-touch-study.md, "What is scored": the kinds a Measure
# covers, old or new.
TARGETED_KINDS = frozenset(
    {
        PlantedDefectKind.LONG_FUNCTION,
        PlantedDefectKind.TANGLED_BRANCHING,
        PlantedDefectKind.LONG_PARAMETER_LIST,
        PlantedDefectKind.COPIED_BLOCK,
        PlantedDefectKind.HUB,
        PlantedDefectKind.MUTABLE_MODULE_STATE,
        PlantedDefectKind.HARD_WIRED_DEPENDENCY,
    }
)
GOOD_WITHOUT_PLUGIN = "kinds Claude Code was good at without the plugin"
# Why: fixed in docs/evaluation/light-touch-study.md, "What is scored": the kinds the first
# held-out study's per-kind rows show Claude Code detecting well without the plugin.
GOOD_WITHOUT_PLUGIN_KINDS = frozenset(
    {
        PlantedDefectKind.MEANINGLESS_NAMES,
        PlantedDefectKind.COPIED_BLOCK,
        PlantedDefectKind.HUB,
        PlantedDefectKind.SCATTERED_LITERALS,
    }
)
STATE_AND_DEPENDENCY = "module state and hard-wired dependency kinds"
# Why: fixed in docs/evaluation/light-touch-study.md, "Amended on 2026-12-22", before any Run on
# the second held-out set. Tangled branching also worsens testability, but is not in the claim.
STATE_AND_DEPENDENCY_KINDS = frozenset(
    {PlantedDefectKind.MUTABLE_MODULE_STATE, PlantedDefectKind.HARD_WIRED_DEPENDENCY}
)
# Why: fixed in docs/evaluation/light-touch-study.md, decision 2: without the plugin Claude
# passed 88.8% of the held-out originals, and a plugin passing under 79% is still mostly
# strictness.
PASS_SHARE_GUARD_MARGIN = 0.10


class JudgedRows(StrEnum):
    EARLIER_STUDIES = "detection overall and the earlier studies' secondary rows"
    TARGETED_KINDS_AND_GUARD = "those, detection on the targeted kinds, and the guard"
    STATE_AND_DEPENDENCY_CLAIM = "detection on the module state and dependency kinds, and the guard"


def lift(scope: str, planted_tally: str, baseline_tally: str) -> Callable[[Counts], float | None]:
    def value_of(counts: Counts) -> float | None:
        planted = ratio(f"{scope} planted {planted_tally}", f"{scope} planted runs")(counts)
        baseline = ratio(f"{scope} baseline {baseline_tally}", f"{scope} baseline runs")(counts)
        return subtract(planted, baseline)

    return value_of


def detection_row(
    scope: str, label: str, direction: Direction, is_primary: bool = False
) -> ComparisonRow:
    return ComparisonRow(
        f"detection{label}: fail share on the primary Characteristic, planted minus baseline",
        direction,
        lift(scope, "fails", "fails"),
        is_primary=is_primary,
    )


def pointing_row(scope: str, label: str, direction: Direction) -> ComparisonRow:
    return ComparisonRow(
        f"detection that points at the defect{label}: fail share citing the planted lines, "
        "minus baseline",
        direction,
        lift(scope, "pointing", "fails"),
    )


def detection_rows(scope: str, label: str, direction: Direction) -> list[ComparisonRow]:
    return [detection_row(scope, label, direction), pointing_row(scope, label, direction)]


DETECTION_ROW = detection_row(ALL, "", Direction.HIGHER_IS_BETTER, is_primary=True)
JUDGED_ROWS = [
    DETECTION_ROW,
    pointing_row(ALL, "", Direction.HIGHER_IS_BETTER),
    *detection_rows(MEASURED, f", {MEASURED}", Direction.HIGHER_IS_BETTER),
    *detection_rows(NOT_MEASURED, f", {NOT_MEASURED}", Direction.HIGHER_IS_BETTER),
]
TARGETED_KINDS_ROW = detection_row(TARGETED, f", {TARGETED}", Direction.HIGHER_IS_BETTER)
GOOD_WITHOUT_PLUGIN_ROW = detection_row(
    GOOD_WITHOUT_PLUGIN, f", {GOOD_WITHOUT_PLUGIN}", Direction.NOT_JUDGED
)
STATE_AND_DEPENDENCY_ROW = detection_row(
    STATE_AND_DEPENDENCY, f", {STATE_AND_DEPENDENCY}", Direction.HIGHER_IS_BETTER, is_primary=True
)
REPORTED_ROWS = [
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
        if not PLANTED_DEFECT_KINDS[kind].is_benign
        for row in detection_rows(f"kind {kind}", f", {kind}", Direction.NOT_JUDGED)
    ],
    ComparisonRow(
        f"{BENIGN}: fail share on the primary Characteristic, changed minus baseline",
        Direction.NOT_JUDGED,
        lift(BENIGN, "fails", "fails"),
    ),
    *[
        ComparisonRow(
            f"{BENIGN}, {kind}: fail share on the primary Characteristic, changed minus baseline",
            Direction.NOT_JUDGED,
            lift(f"kind {kind}", "fails", "fails"),
        )
        for kind in PlantedDefectKind
        if PLANTED_DEFECT_KINDS[kind].is_benign
    ],
    ComparisonRow(
        "cost per Run (USD)", Direction.NOT_JUDGED, ratio(f"{ALL} cost usd", f"{ALL} runs"), True
    ),
]


PASS_SHARE_GUARD_ROW = ComparisonRow(
    "guard: pass share on the originals, holds if the lower end of its interval is above "
    f"{-100 * PASS_SHARE_GUARD_MARGIN:.1f} pt",
    Direction.HIGHER_IS_BETTER,
    ratio("pass", "verdicts"),
    guard_margin=PASS_SHARE_GUARD_MARGIN,
)
ORIGINAL_ROWS = [
    ComparisonRow("originals: pass share", Direction.NOT_JUDGED, ratio("pass", "verdicts")),
    *[
        ComparisonRow(
            f"originals: pass share, {characteristic}",
            Direction.NOT_JUDGED,
            ratio(f"{characteristic} pass", f"{characteristic} verdicts"),
        )
        for characteristic in Characteristic
    ],
    ComparisonRow(
        "originals: stability, share of pairs with one Verdict in every Run",
        Direction.NOT_JUDGED,
        ratio("unanimous pairs", "repeated pairs"),
    ),
]


def list_planted_rows(judged_rows: JudgedRows) -> list[ComparisonRow]:
    if judged_rows is JudgedRows.EARLIER_STUDIES:
        return [*JUDGED_ROWS, *REPORTED_ROWS]
    rows = [*JUDGED_ROWS, TARGETED_KINDS_ROW, GOOD_WITHOUT_PLUGIN_ROW, *REPORTED_ROWS]
    if judged_rows is JudgedRows.TARGETED_KINDS_AND_GUARD:
        return rows
    return [
        STATE_AND_DEPENDENCY_ROW,
        *[replace(row, direction=Direction.NOT_JUDGED, is_primary=False) for row in rows],
    ]


def list_original_rows(judged_rows: JudgedRows) -> list[ComparisonRow]:
    guard = [] if judged_rows is JudgedRows.EARLIER_STUDIES else [PASS_SHARE_GUARD_ROW]
    return [*guard, *ORIGINAL_ROWS]


@dataclass(frozen=True)
class BetterClaim:
    primary: ComparedRow
    guard: ComparedRow

    @property
    def does_guard_hold(self) -> bool:
        return self.guard.outcome is ComparisonOutcome.GUARD_HOLDS

    @property
    def is_narrow(self) -> bool:
        return self.primary.name == STATE_AND_DEPENDENCY_ROW.name

    @property
    def is_better(self) -> bool:
        return self.primary.outcome is ComparisonOutcome.COMPARED_BETTER and self.does_guard_hold


def find_better_claim(rows: list[ComparedRow]) -> BetterClaim | None:
    rows_by_name = {row.name: row for row in rows}
    if PASS_SHARE_GUARD_ROW.name not in rows_by_name:
        return None
    primary = rows_by_name.get(STATE_AND_DEPENDENCY_ROW.name) or rows_by_name[DETECTION_ROW.name]
    return BetterClaim(primary, rows_by_name[PASS_SHARE_GUARD_ROW.name])
