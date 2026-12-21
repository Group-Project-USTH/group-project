from collections.abc import Callable

from maintainability_lens.evaluation.paired_comparison import (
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


def lift(scope: str, planted_tally: str, baseline_tally: str) -> Callable[[Counts], float | None]:
    def value_of(counts: Counts) -> float | None:
        planted = ratio(f"{scope} planted {planted_tally}", f"{scope} planted runs")(counts)
        baseline = ratio(f"{scope} baseline {baseline_tally}", f"{scope} baseline runs")(counts)
        return subtract(planted, baseline)

    return value_of


def detection_rows(
    scope: str, label: str, direction: Direction, is_primary: bool = False
) -> list[ComparisonRow]:
    return [
        ComparisonRow(
            f"detection{label}: fail share on the primary Characteristic, planted minus baseline",
            direction,
            lift(scope, "fails", "fails"),
            is_primary=is_primary,
        ),
        ComparisonRow(
            f"detection that points at the defect{label}: fail share citing the planted lines, "
            "minus baseline",
            direction,
            lift(scope, "pointing", "fails"),
        ),
    ]


ROWS = [
    *detection_rows(ALL, "", Direction.HIGHER_IS_BETTER, is_primary=True),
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
