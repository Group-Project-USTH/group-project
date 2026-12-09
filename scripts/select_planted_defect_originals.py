import json
import random
import sys
from pathlib import Path

from maintainability_lens.evaluation import load_recorded_findings
from maintainability_lens.schemas import Characteristic, Verdict

# Why: fixed in docs/evaluation/planted-defects.md, "Choosing the original files".
SELECTION_REPETITIONS = (0, 1, 2)
PASSES_NEEDED = 2
SEED = 0


def count_passes(findings_file: Path) -> dict[tuple[str, Characteristic], int]:
    latest = {
        (entry.file_id, entry.repetition): entry for entry in load_recorded_findings(findings_file)
    }
    passes: dict[tuple[str, Characteristic], int] = {}
    for (file_id, repetition), entry in latest.items():
        if repetition not in SELECTION_REPETITIONS:
            continue
        for finding in entry.findings:
            key = (file_id, finding.characteristic)
            passes[key] = passes.get(key, 0) + (finding.verdict is Verdict.PASS)
    return passes


def order_eligible_originals(findings_files: list[Path]) -> dict[str, list[str]]:
    passes_per_approach = [count_passes(findings_file) for findings_file in findings_files]
    file_ids = sorted({file_id for passes in passes_per_approach for file_id, _ in passes})
    ordered = {}
    for characteristic in Characteristic:
        eligible = [
            file_id
            for file_id in file_ids
            if all(
                passes.get((file_id, characteristic), 0) >= PASSES_NEEDED
                for passes in passes_per_approach
            )
        ]
        random.Random(SEED).shuffle(eligible)
        ordered[characteristic.value] = eligible
    return ordered


if __name__ == "__main__":
    print(json.dumps(order_eligible_originals([Path(path) for path in sys.argv[1:]]), indent=2))
