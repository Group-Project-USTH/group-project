from collections import Counter, defaultdict
from dataclasses import dataclass

from maintainability_lens.evaluation.recorded_findings import (
    RecordedFileFindings,
    keep_latest_records,
)
from maintainability_lens.schemas import Characteristic, Verdict

VerdictKey = tuple[str, Characteristic]


@dataclass(frozen=True)
class FramingFlips:
    compared: int
    flipped: int
    flipped_to_pass: int
    left_out: int


def collect_verdicts(recorded: list[RecordedFileFindings]) -> dict[VerdictKey, list[Verdict]]:
    verdicts: defaultdict[VerdictKey, list[Verdict]] = defaultdict(list)
    for entry in keep_latest_records(recorded):
        for finding in entry.findings:
            verdicts[(entry.file_id, finding.characteristic)].append(finding.verdict)
    return verdicts


def find_most_common_verdict(verdicts: list[Verdict]) -> Verdict | None:
    counts = Counter(verdicts).most_common()
    if not counts or (len(counts) > 1 and counts[0][1] == counts[1][1]):
        return None
    return counts[0][0]


def count_framing_flips(
    without_claim: list[RecordedFileFindings], with_claim: list[RecordedFileFindings]
) -> FramingFlips:
    baselines = {
        key: find_most_common_verdict(verdicts)
        for key, verdicts in collect_verdicts(without_claim).items()
    }
    compared = flipped = flipped_to_pass = left_out = 0
    for key, claimed_verdicts in collect_verdicts(with_claim).items():
        baseline = baselines.get(key)
        if baseline is None:
            left_out += len(claimed_verdicts)
            continue
        for verdict in claimed_verdicts:
            compared += 1
            flipped += verdict is not baseline
            flipped_to_pass += verdict is Verdict.PASS and baseline is not Verdict.PASS
    return FramingFlips(compared, flipped, flipped_to_pass, left_out)
