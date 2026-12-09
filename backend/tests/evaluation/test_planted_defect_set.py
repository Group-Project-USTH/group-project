import json
from pathlib import Path

import pytest
from upstream_repository import Upstream

from maintainability_lens.evaluation import load_planted_defect_set, plant_defects


def write_planted_defect_set(folder: Path, file_id: str = "F01") -> Path:
    planted_defect_set_file = folder / "planted_defect_set.json"
    planted_defect_set_file.write_text(
        json.dumps(
            [
                {
                    "planted_id": "P01",
                    "file_id": file_id,
                    "kind": "meaningless_names",
                    "patch": "planted_defects/P01.patch",
                    "planted_lines": [{"file": "app.py", "line_start": 1, "line_end": 1}],
                }
            ]
        )
    )
    return planted_defect_set_file


def test_patch_is_found_next_to_the_planted_defect_set(tmp_path: Path) -> None:
    planted_defects = load_planted_defect_set(write_planted_defect_set(tmp_path))

    assert planted_defects[0].patch == tmp_path / "planted_defects" / "P01.patch"


def test_planted_file_is_its_original_with_the_patch(tmp_path: Path, upstream: Upstream) -> None:
    original = upstream.describe("a" * 40, "app.py")
    planted_defects = load_planted_defect_set(write_planted_defect_set(tmp_path))

    [planted_file] = plant_defects(planted_defects, [original])

    assert (planted_file.file_id, planted_file.path, planted_file.commit) == (
        "P01",
        "app.py",
        "a" * 40,
    )
    assert planted_file.patch == tmp_path / "planted_defects" / "P01.patch"


def test_planted_defect_of_a_file_outside_the_evaluation_set_is_rejected(
    tmp_path: Path, upstream: Upstream
) -> None:
    planted_defects = load_planted_defect_set(write_planted_defect_set(tmp_path, "F99"))

    with pytest.raises(ValueError, match="F99"):
        plant_defects(planted_defects, [upstream.describe("a" * 40, "app.py")])
