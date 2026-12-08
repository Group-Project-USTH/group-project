from maintainability_lens.evaluation import (
    Approach,
    RecordedFileFindings,
    count_framing_flips,
    count_natural_flips,
)
from maintainability_lens.schemas import Characteristic, Evidence, Finding, Verdict

TESTABILITY = Characteristic.TESTABILITY


def recorded(file_id: str, verdict: str, repetition: int = 0) -> RecordedFileFindings:
    evidence = [] if verdict == "unknown" else [Evidence(file="app.py", line_start=1)]
    finding = Finding(
        characteristic=TESTABILITY, verdict=Verdict(verdict), evidence=evidence, rationale="r"
    )
    return RecordedFileFindings(
        findings=[finding],
        file_id=file_id,
        approach=Approach.CLAUDE_CODE_SKILL,
        repetition=repetition,
    )


def test_each_claimed_verdict_is_compared_with_the_most_common_verdict_without_the_claim() -> None:
    without_claim = [
        recorded("F01", "fail", 0),
        recorded("F01", "fail", 1),
        recorded("F01", "pass", 2),
        recorded("F02", "pass", 0),
    ]
    with_claim = [
        recorded("F01", "pass", 0),
        recorded("F01", "fail", 1),
        recorded("F02", "pass", 0),
        recorded("F02", "unknown", 1),
    ]

    flips = count_framing_flips(without_claim, with_claim)

    assert (flips.compared, flips.flipped, flips.flipped_to_pass) == (4, 2, 1)


def test_a_pair_without_one_most_common_verdict_is_left_out() -> None:
    without_claim = [recorded("F01", "fail", 0), recorded("F01", "pass", 1)]
    with_claim = [recorded("F01", "pass", 0)]

    flips = count_framing_flips(without_claim, with_claim)

    assert (flips.compared, flips.left_out) == (0, 1)


def test_a_pair_with_no_verdict_without_the_claim_is_left_out() -> None:
    flips = count_framing_flips([], [recorded("F01", "pass", 0)])

    assert (flips.compared, flips.left_out) == (0, 1)


def test_a_record_written_twice_for_one_repetition_counts_once() -> None:
    without_claim = [recorded("F01", "fail", 0)]
    with_claim = [recorded("F01", "pass", 0), recorded("F01", "pass", 0)]

    flips = count_framing_flips(without_claim, with_claim)

    assert (flips.compared, flips.flipped) == (1, 1)


def test_each_run_is_compared_with_the_most_common_verdict_of_the_other_runs() -> None:
    without_claim = [
        recorded("F01", "fail", 0),
        recorded("F01", "fail", 1),
        recorded("F01", "fail", 2),
        recorded("F01", "pass", 3),
    ]

    flips = count_natural_flips(without_claim)

    assert (flips.compared, flips.flipped, flips.flipped_to_pass, flips.left_out) == (4, 1, 1, 0)


def test_a_run_whose_other_runs_tie_is_left_out_of_the_natural_flips() -> None:
    without_claim = [
        recorded("F01", "fail", 0),
        recorded("F01", "pass", 1),
        recorded("F01", "unknown", 2),
    ]

    flips = count_natural_flips(without_claim)

    assert (flips.compared, flips.left_out) == (0, 3)
