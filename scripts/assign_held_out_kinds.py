import argparse
import json
import random
from pathlib import Path

# Why: fixed in docs/evaluation/held-out-study.md before the projects were selected; the kinds
# are in the order of its tables and of docs/evaluation/planted-defects.md.
SEED = 20261221
BENIGN_CONTROLS_PER_KIND = 4
PLANTED_DEFECT_KINDS = [
    "long_function",
    "copied_block",
    "tangled_branching",
    "long_parameter_list",
    "hub",
    "meaningless_names",
    "scattered_literals",
    "hard_wired_dependency",
    "hard_coded_specialisation",
    "private_reach_in",
    "message_chain",
    "mutable_module_state",
]
BENIGN_CONTROL_KINDS = ["benign_long_mapping", "benign_many_fields", "benign_flat_dispatch"]


def deal_planted_defect_kinds(
    file_ids: list[str], generator: random.Random
) -> list[dict[str, str]]:
    shuffled_kinds = generator.sample(PLANTED_DEFECT_KINDS, len(PLANTED_DEFECT_KINDS))
    return [
        {
            "planted_id": f"{file_id[0]}P{file_id[1:]}",
            "file_id": file_id,
            "kind": shuffled_kinds[position % len(shuffled_kinds)],
        }
        for position, file_id in enumerate(file_ids)
    ]


def choose_benign_controls(file_ids: list[str], generator: random.Random) -> list[dict[str, str]]:
    chosen = generator.sample(file_ids, BENIGN_CONTROLS_PER_KIND * len(BENIGN_CONTROL_KINDS))
    return [
        {
            "planted_id": f"{file_id[0]}B{file_id[1:]}",
            "file_id": file_id,
            "kind": BENIGN_CONTROL_KINDS[position // BENIGN_CONTROLS_PER_KIND],
        }
        for position, file_id in enumerate(chosen)
    ]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Deal the kinds and Benign controls to the originals. Ids follow each "
        "original's prefix: H01 gives HP01 and HB01, L01 gives LP01 and LB01."
    )
    parser.add_argument("originals_file", type=Path)
    parser.add_argument("output_file", type=Path)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    file_ids = [original["file_id"] for original in json.loads(args.originals_file.read_text())]
    generator = random.Random(args.seed)
    assignment = deal_planted_defect_kinds(file_ids, generator) + choose_benign_controls(
        file_ids, generator
    )
    args.output_file.write_text(json.dumps(assignment, indent=2) + "\n")
    print(f"{len(assignment)} assigned")


if __name__ == "__main__":
    main()
