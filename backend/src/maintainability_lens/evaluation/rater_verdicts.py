from pathlib import Path

from pydantic import BaseModel, TypeAdapter

from maintainability_lens.schemas import Characteristic, Verdict


class RaterVerdict(BaseModel):
    rater: str
    file_id: str
    characteristic: Characteristic
    verdict: Verdict


def load_rater_verdicts(rater_verdicts_file: Path) -> list[RaterVerdict]:
    rater_verdicts = TypeAdapter(list[RaterVerdict]).validate_json(rater_verdicts_file.read_bytes())
    given_pairs = set()
    for entry in rater_verdicts:
        given_pair = (entry.rater, entry.file_id, entry.characteristic)
        if given_pair in given_pairs:
            raise ValueError(
                f"{entry.rater} gave {entry.file_id} {entry.characteristic.value} "
                "more than one Verdict"
            )
        given_pairs.add(given_pair)
    return rater_verdicts
