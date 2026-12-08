from pathlib import Path

from maintainability_lens.evaluation import (
    Approach,
    ApproachRuns,
    ComparisonOutcome,
    RecordedFileFindings,
    compare_approaches,
)
from maintainability_lens.schemas import Characteristic, Evidence, Finding, Verdict

FILE_IDS = ["F01", "F02", "F03", "F04"]


def recorded(file_id: str, verdict: str, repetition: int, cited_file: str) -> RecordedFileFindings:
    finding = Finding(
        characteristic=Characteristic.TESTABILITY,
        verdict=Verdict(verdict),
        evidence=[Evidence(file=cited_file, line_start=1)],
        rationale="r",
    )
    return RecordedFileFindings(
        findings=[finding],
        file_id=file_id,
        approach=Approach.CLAUDE_CODE_SKILL,
        repetition=repetition,
        cost_usd=0.5,
    )


def runs_of(verdicts: list[str], cited_file: str = "app.py") -> list[RecordedFileFindings]:
    return [
        recorded(file_id, verdict, repetition, cited_file)
        for file_id in FILE_IDS
        for repetition, verdict in enumerate(verdicts)
    ]


def checkouts(tmp_path: Path) -> dict[str, Path]:
    (tmp_path / "app.py").write_text("x = 1\n")
    return dict.fromkeys(FILE_IDS, tmp_path)


def compare(tmp_path: Path, with_plugin: ApproachRuns, without_plugin: ApproachRuns) -> dict:
    rows = compare_approaches(with_plugin, without_plugin, checkouts(tmp_path), resamples=200)
    return {row.name: row for row in rows}


def test_steadier_verdicts_with_the_plugin_are_judged_better(tmp_path: Path) -> None:
    with_plugin = ApproachRuns(runs_of(["fail"] * 5), runs_of(["fail"] * 5))
    without_plugin = ApproachRuns(
        runs_of(["fail", "fail", "fail", "pass", "pass"]), runs_of(["fail"] * 5)
    )

    rows = compare(tmp_path, with_plugin, without_plugin)

    stability = rows["stability: share of pairs with one Verdict in every Run"]
    assert (stability.with_plugin, stability.without_plugin, stability.difference) == (1, 0, 1)
    assert stability.outcome is ComparisonOutcome.WITH_PLUGIN_BETTER


def test_flips_beyond_the_natural_rate_count_against_an_approach(tmp_path: Path) -> None:
    with_plugin = ApproachRuns(runs_of(["fail"] * 5), runs_of(["fail"] * 5))
    without_plugin = ApproachRuns(runs_of(["fail"] * 5), runs_of(["pass"] * 5))

    rows = compare(tmp_path, with_plugin, without_plugin)

    excess = rows["framing: flip rate with the claim minus the natural flip rate"]
    assert (excess.with_plugin, excess.without_plugin) == (0, 1)
    assert excess.outcome is ComparisonOutcome.WITH_PLUGIN_BETTER
    to_pass = rows["framing: flip rate to pass with the claim minus the natural one"]
    assert to_pass.outcome is ComparisonOutcome.WITH_PLUGIN_BETTER


def test_evidence_that_does_not_hold_counts_against_an_approach(tmp_path: Path) -> None:
    with_plugin = ApproachRuns(runs_of(["fail"] * 5), runs_of(["fail"] * 5))
    without_plugin = ApproachRuns(
        runs_of(["fail"] * 5, cited_file="missing.py"), runs_of(["fail"] * 5)
    )

    rows = compare(tmp_path, with_plugin, without_plugin)

    evidence = rows["Evidence that holds: share of cited Evidence"]
    assert (evidence.with_plugin, evidence.without_plugin) == (1, 0.5)
    assert evidence.outcome is ComparisonOutcome.WITH_PLUGIN_BETTER


def test_equal_runs_show_no_difference_and_leniency_is_not_judged(tmp_path: Path) -> None:
    runs = ApproachRuns(runs_of(["fail", "pass", "pass"]), runs_of(["pass"] * 3))

    rows = compare(tmp_path, runs, runs)

    assert rows["stability: share of pairs with one Verdict in every Run"].outcome is (
        ComparisonOutcome.NO_DIFFERENCE
    )
    leniency = rows["leniency: pass share"]
    assert (leniency.with_plugin, leniency.outcome) == (2 / 3, ComparisonOutcome.NOT_JUDGED)
    assert rows["cost per Run (USD)"].with_plugin == 0.5


def test_a_row_without_runs_to_compare_is_not_computed(tmp_path: Path) -> None:
    with_plugin = ApproachRuns(runs_of(["fail"] * 5), runs_of(["fail"] * 5))
    without_plugin = ApproachRuns([], [])

    rows = compare(tmp_path, with_plugin, without_plugin)

    stability = rows["stability: share of pairs with one Verdict in every Run"]
    assert (stability.without_plugin, stability.outcome) == (None, ComparisonOutcome.NOT_COMPUTED)
