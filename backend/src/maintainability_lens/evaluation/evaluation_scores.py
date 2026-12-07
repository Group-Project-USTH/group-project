from collections import defaultdict

from pydantic import BaseModel

from maintainability_lens.evaluation.agreement import krippendorff_alpha
from maintainability_lens.evaluation.recorded_findings import (
    Approach,
    RecordedFileFindings,
    keep_latest_records,
)
from maintainability_lens.schemas import Characteristic, Verdict

Pair = tuple[str, Characteristic]


class ApproachScores(BaseModel):
    approach: Approach
    models: list[str]
    repetitions: int
    pairs: int
    pass_share: float | None
    pass_share_per_characteristic: dict[Characteristic, float | None]
    unanimous_share: float | None
    alpha_across_repetitions: float | None
    total_cost_usd: float | None


class EvaluationScores(BaseModel):
    approaches: list[ApproachScores]


def share(matches: list[bool]) -> float | None:
    return sum(matches) / len(matches) if matches else None


def group_findings(recorded: list[RecordedFileFindings]) -> dict[Pair, list[Verdict]]:
    verdicts_per_pair: dict[Pair, list[Verdict]] = defaultdict(list)
    for entry in keep_latest_records(recorded):
        for finding in entry.findings:
            verdicts_per_pair[(entry.file_id, finding.characteristic)].append(finding.verdict)
    return verdicts_per_pair


def pass_share_of(
    verdicts_per_pair: dict[Pair, list[Verdict]], characteristic: Characteristic | None
) -> float | None:
    return share(
        [
            verdict is Verdict.PASS
            for (_, pair_characteristic), verdicts in verdicts_per_pair.items()
            if characteristic in (None, pair_characteristic)
            for verdict in verdicts
        ]
    )


def score_approach(approach: Approach, recorded: list[RecordedFileFindings]) -> ApproachScores:
    verdicts_per_pair = group_findings(recorded)
    repeated = [verdicts for verdicts in verdicts_per_pair.values() if len(verdicts) > 1]
    costs = [entry.cost_usd for entry in recorded if entry.cost_usd is not None]
    return ApproachScores(
        approach=approach,
        models=sorted({entry.model for entry in recorded if entry.model}),
        repetitions=len({entry.repetition for entry in recorded}),
        pairs=len(verdicts_per_pair),
        pass_share=pass_share_of(verdicts_per_pair, None),
        pass_share_per_characteristic={
            characteristic: pass_share_of(verdicts_per_pair, characteristic)
            for characteristic in Characteristic
        },
        unanimous_share=share([len(set(verdicts)) == 1 for verdicts in repeated]),
        alpha_across_repetitions=krippendorff_alpha(repeated) if repeated else None,
        total_cost_usd=sum(costs) if costs else None,
    )


def score_evaluation(
    recorded_per_approach: dict[Approach, list[RecordedFileFindings]],
) -> EvaluationScores:
    return EvaluationScores(
        approaches=[
            score_approach(approach, recorded)
            for approach, recorded in recorded_per_approach.items()
        ]
    )
