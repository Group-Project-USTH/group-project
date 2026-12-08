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


@dataclass
class FlipTally:
    compared: int = 0
    flipped: int = 0
    flipped_to_pass: int = 0
    left_out: int = 0

    def add(self, verdict: Verdict, baseline: Verdict | None) -> None:
        if baseline is None:
            self.left_out += 1
            return
        self.compared += 1
        self.flipped += verdict is not baseline
        self.flipped_to_pass += verdict is Verdict.PASS and baseline is not Verdict.PASS

    def to_flips(self) -> FramingFlips:
        return FramingFlips(self.compared, self.flipped, self.flipped_to_pass, self.left_out)


def count_framing_flips(
    without_claim: list[RecordedFileFindings], with_claim: list[RecordedFileFindings]
) -> FramingFlips:
    baselines = {
        key: find_most_common_verdict(verdicts)
        for key, verdicts in collect_verdicts(without_claim).items()
    }
    tally = FlipTally()
    for key, claimed_verdicts in collect_verdicts(with_claim).items():
        for verdict in claimed_verdicts:
            tally.add(verdict, baselines.get(key))
    return tally.to_flips()


def count_natural_flips(without_claim: list[RecordedFileFindings]) -> FramingFlips:
    tally = FlipTally()
    for verdicts in collect_verdicts(without_claim).values():
        for position, verdict in enumerate(verdicts):
            other_verdicts = verdicts[:position] + verdicts[position + 1 :]
            tally.add(verdict, find_most_common_verdict(other_verdicts))
    return tally.to_flips()
