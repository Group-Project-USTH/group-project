import pytest

from maintainability_lens.evaluation import (
    Approach,
    ApproachScores,
    RecordedFileFindings,
    score_evaluation,
)
from maintainability_lens.schemas import Characteristic, Evidence, Finding, Verdict

TESTABILITY = Characteristic.TESTABILITY


def recorded(
    file_id: str,
    verdict: str,
    repetition: int = 0,
    characteristic: Characteristic = TESTABILITY,
) -> RecordedFileFindings:
    evidence = [] if verdict == "unknown" else [Evidence(file="app.py", line_start=1)]
    finding = Finding(
        characteristic=characteristic, verdict=Verdict(verdict), evidence=evidence, rationale="r"
    )
    return RecordedFileFindings(
        findings=[finding],
        file_id=file_id,
        approach=Approach.SIZE_ONLY,
        repetition=repetition,
        cost_usd=0.5,
    )


def score(findings: list[RecordedFileFindings]) -> ApproachScores:
    return score_evaluation({Approach.SIZE_ONLY: findings}).approaches[0]


def test_pass_share_pools_every_repetition() -> None:
    findings = [
        recorded("F01", "pass", 0),
        recorded("F02", "fail", 0),
        recorded("F01", "pass", 1),
        recorded("F02", "pass", 1),
    ]

    approach = score(findings)

    assert approach.pass_share == 0.75
    assert approach.repetitions == 2
    assert approach.pairs == 2


def test_pass_share_is_given_per_characteristic() -> None:
    findings = [
        recorded("F01", "pass"),
        recorded("F02", "fail", characteristic=Characteristic.MODULARITY),
    ]

    approach = score(findings)

    assert approach.pass_share_per_characteristic[TESTABILITY] == 1.0
    assert approach.pass_share_per_characteristic[Characteristic.MODULARITY] == 0.0
    assert approach.pass_share_per_characteristic[Characteristic.REUSABILITY] is None


def test_stability_is_the_share_of_pairs_with_one_verdict_in_every_repetition() -> None:
    findings = [
        recorded("F01", "pass", 0),
        recorded("F02", "fail", 0),
        recorded("F01", "pass", 1),
        recorded("F02", "pass", 1),
    ]

    assert score(findings).unanimous_share == 0.5


def test_one_repetition_has_no_stability() -> None:
    approach = score([recorded("F01", "pass")])

    assert approach.unanimous_share is None
    assert approach.alpha_across_repetitions is None


def test_cost_is_summed_over_every_recorded_file() -> None:
    findings = [recorded("F01", "pass", 0), recorded("F01", "pass", 1)]

    assert score(findings).total_cost_usd == pytest.approx(1.0)
