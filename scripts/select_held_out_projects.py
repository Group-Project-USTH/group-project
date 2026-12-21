import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from select_calibration_set import (
    EVALUATION_SET_FILE,
    MINIMUM_PRODUCTION_LINES_OF_CODE,
    SNAPSHOT_URL,
    CalibrationSystem,
    check_out_python_files,
    find_candidate_systems,
    total_production,
)

from maintainability_lens.measures import measure_project
from maintainability_lens.schemas import MeasureName

CALIBRATION_SET_FILE = EVALUATION_SET_FILE.parent / "calibration_set.json"
# Why: fixed in docs/evaluation/held-out-study.md; the Calibration set ends at download rank 180.
FIRST_RANK = 181
PROJECT_COUNT = 12
# Why: the patches store a few lines of each original, so only permissive licences qualify.
PERMISSIVE_LICENCES = {
    "MIT",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "Apache-2.0",
    "MPL-2.0",
    "ISC",
    "Unlicense",
}


def list_used_repository_urls(excluded_projects_files: list[Path]) -> set[str]:
    calibration_systems = json.loads(CALIBRATION_SET_FILE.read_text())["systems"]
    evaluation_files = json.loads(EVALUATION_SET_FILE.read_text())
    excluded_projects = [
        project
        for projects_file in excluded_projects_files
        for project in json.loads(projects_file.read_text())["projects"]
    ]
    return {
        listed["repository_url"].lower()
        for listed in [*calibration_systems, *evaluation_files, *excluded_projects]
    }


def select_projects(
    snapshot: dict[str, object],
    checkouts: Path,
    first_rank: int,
    project_count: int,
    excluded_projects_files: list[Path],
) -> list[CalibrationSystem]:
    rows = snapshot["rows"]
    assert isinstance(rows, list)
    selected: list[CalibrationSystem] = []
    for system in find_candidate_systems(
        [row["project"] for row in rows],
        list_used_repository_urls(excluded_projects_files),
        first_rank,
    ):
        if system.licence not in PERMISSIVE_LICENCES:
            print(f"{system.download_rank:5} {system.project}: {system.licence}", file=sys.stderr)
            continue
        project_measures = measure_project(check_out_python_files(system, checkouts))
        lines_of_code = total_production(project_measures, MeasureName.FILE_LINES_OF_CODE)
        print(f"{system.download_rank:5} {system.project}: {lines_of_code} LOC", file=sys.stderr)
        if lines_of_code < MINIMUM_PRODUCTION_LINES_OF_CODE:
            continue
        selected.append(system)
        if len(selected) == project_count:
            break
    return selected


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot_file", type=Path)
    parser.add_argument("checkouts", type=Path)
    parser.add_argument("output_file", type=Path)
    parser.add_argument("--first-rank", type=int, default=FIRST_RANK)
    parser.add_argument("--project-count", type=int, default=PROJECT_COUNT)
    parser.add_argument(
        "--exclude-projects",
        type=Path,
        nargs="*",
        default=[],
        help="Projects files of earlier held-out sets; their repositories are not taken again.",
    )
    args = parser.parse_args()
    snapshot = json.loads(args.snapshot_file.read_text())
    projects = select_projects(
        snapshot, args.checkouts, args.first_rank, args.project_count, args.exclude_projects
    )
    held_out_projects = {
        "snapshot": {"url": SNAPSHOT_URL, "last_update": snapshot["last_update"]},
        "first_rank": args.first_rank,
        "projects": [asdict(project) for project in projects],
    }
    args.output_file.write_text(json.dumps(held_out_projects, indent=2) + "\n")
    print(f"{len(projects)} projects, last at download rank {projects[-1].download_rank}")


if __name__ == "__main__":
    main()
