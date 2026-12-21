import argparse
import json
import random
import subprocess
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from maintainability_lens.measures import measure_project
from maintainability_lens.schemas import MeasureName


@dataclass(frozen=True)
class SourceProject:
    name: str
    repository_url: str
    commit: str
    licence: str


SOURCE_PROJECTS = [
    SourceProject(
        "beets",
        "https://github.com/beetbox/beets",
        "d3631b205a1bc47f62639b95b2cfcb0c124ec909",
        "MIT",
    ),
    SourceProject(
        "httpx",
        "https://github.com/encode/httpx",
        "7cff5f79bc78649bbcd3fd9aa7a74c86e0f63016",
        "BSD-3-Clause",
    ),
    SourceProject(
        "requests",
        "https://github.com/psf/requests",
        "3c7baaa05ab4aa49cc819ce3a819d260de19c157",
        "Apache-2.0",
    ),
    SourceProject(
        "rich",
        "https://github.com/Textualize/rich",
        "3a109ccdffe5b2d0e30684a304fbd388e99ce57b",
        "MIT",
    ),
    SourceProject(
        "tqdm",
        "https://github.com/tqdm/tqdm",
        "9cf5a12b1f955468a17f0ba3c59092b23e4258ac",
        "MPL-2.0 and MIT",
    ),
    SourceProject(
        "youtube-dl",
        "https://github.com/ytdl-org/youtube-dl",
        "bc069d2bb40bcbc5bdfdf352ca15bf586c7792cb",
        "Unlicense",
    ),
]

RANDOM_SEED = 20261117
FILES_PER_SIZE_BAND = 10
MAXIMUM_FILES_PER_PROJECT = 6
MINIMUM_UNITS_PER_FILE = 2
# Why: sized for rating by hand, about 10-15 minutes per file (Borg et al. 2024); larger
# files would not fit that budget, smaller ones give too little to judge.
SIZE_BANDS = [(30, 149), (150, 349), (350, 600)]
# Why: SIG 2007 cyclomatic complexity risk bands (Heitlager, Kuipers and Visser, QUATIC 2007).
COMPLEXITY_BANDS = [(1, 10), (11, 20), (21, None)]


@dataclass(frozen=True)
class CandidateFile:
    project: SourceProject
    path: str
    lines_of_code: int
    worst_cyclomatic_complexity: int


def check_out(project: SourceProject, corpus_directory: Path) -> Path:
    checkout = corpus_directory / project.name
    if not checkout.exists():
        subprocess.run(["git", "init", "-q", str(checkout)], check=True)
        subprocess.run(
            [
                "git",
                "-C",
                str(checkout),
                "fetch",
                "-q",
                "--depth",
                "1",
                project.repository_url,
                project.commit,
            ],
            check=True,
        )
        subprocess.run(["git", "-C", str(checkout), "checkout", "-q", "FETCH_HEAD"], check=True)
    head = subprocess.run(
        ["git", "-C", str(checkout), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    if head.stdout.strip() != project.commit:
        raise SystemExit(f"{checkout} is not at {project.commit}")
    return checkout


def find_candidate_files(project: SourceProject, checkout: Path) -> list[CandidateFile]:
    lines_of_code: dict[str, int] = {}
    complexities: dict[str, list[int]] = {}
    for measure in measure_project(checkout).measures:
        if measure.is_test_code:
            continue
        if measure.name == MeasureName.FILE_LINES_OF_CODE:
            lines_of_code[measure.file] = measure.value
        if measure.name == MeasureName.CYCLOMATIC_COMPLEXITY:
            complexities.setdefault(measure.file, []).append(measure.value)
    return [
        CandidateFile(project, path, lines_of_code[path], max(complexities[path]))
        for path in sorted(lines_of_code)
        if len(complexities.get(path, [])) >= MINIMUM_UNITS_PER_FILE
    ]


def is_in_band(value: int, band: tuple[int, int | None]) -> bool:
    lowest, highest = band
    return value >= lowest and (highest is None or value <= highest)


def pick_from_cell(
    cell: list[CandidateFile],
    count: int,
    picks_per_project: Counter[str],
    generator: random.Random,
    maximum_files_per_project: int,
) -> list[CandidateFile]:
    pool = generator.sample(cell, len(cell))
    picked: list[CandidateFile] = []
    while len(picked) < count:
        open_pool = [
            candidate
            for candidate in pool
            if picks_per_project[candidate.project.name] < maximum_files_per_project
        ]
        if not open_pool:
            break
        choice = min(open_pool, key=lambda candidate: picks_per_project[candidate.project.name])
        pool.remove(choice)
        picked.append(choice)
        picks_per_project[choice.project.name] += 1
    return picked


def split_evenly(total: int, parts: int) -> list[int]:
    return [total // parts + (1 if index < total % parts else 0) for index in range(parts)]


def select_evaluation_set(
    candidates: list[CandidateFile],
    seed: int,
    files_per_size_band: int = FILES_PER_SIZE_BAND,
    maximum_files_per_project: int = MAXIMUM_FILES_PER_PROJECT,
) -> list[CandidateFile]:
    generator = random.Random(seed)
    picks_per_project: Counter[str] = Counter()
    selected: list[CandidateFile] = []
    for size_band in SIZE_BANDS:
        in_size_band = [
            candidate for candidate in candidates if is_in_band(candidate.lines_of_code, size_band)
        ]
        cells = [
            [
                candidate
                for candidate in in_size_band
                if is_in_band(candidate.worst_cyclomatic_complexity, band)
            ]
            for band in COMPLEXITY_BANDS
        ]
        cells_by_scarcity = sorted(range(len(cells)), key=lambda index: len(cells[index]))
        remaining = files_per_size_band
        for position, index in enumerate(cells_by_scarcity):
            share = split_evenly(remaining, len(cells) - position)[0]
            picked = pick_from_cell(
                cells[index], share, picks_per_project, generator, maximum_files_per_project
            )
            selected.extend(picked)
            remaining -= len(picked)
    return generator.sample(selected, len(selected))


def describe(position: int, candidate: CandidateFile, id_prefix: str) -> dict[str, str]:
    project = candidate.project
    return {
        "file_id": f"{id_prefix}{position:02d}",
        "project": project.name,
        "licence": project.licence,
        "repository_url": project.repository_url,
        "commit": project.commit,
        "path": candidate.path,
        "url": f"{project.repository_url}/blob/{project.commit}/{candidate.path}",
    }


def load_excluded_files(excluded_sets: list[Path]) -> set[tuple[str, str]]:
    return {
        (listed["project"], listed["path"])
        for excluded_set in excluded_sets
        for listed in json.loads(excluded_set.read_text())
    }


def load_source_projects(projects_file: Path | None) -> list[SourceProject]:
    if projects_file is None:
        return SOURCE_PROJECTS
    return [
        SourceProject(
            project["project"], project["repository_url"], project["commit"], project["licence"]
        )
        for project in json.loads(projects_file.read_text())["projects"]
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("corpus_directory", type=Path)
    parser.add_argument("output_file", type=Path)
    parser.add_argument("--seed", type=int, default=RANDOM_SEED)
    parser.add_argument("--id-prefix", default="F")
    parser.add_argument(
        "--first-id-number",
        type=int,
        default=1,
        help="Number of the first id, to continue an earlier draw on new projects.",
    )
    parser.add_argument("--exclude", type=Path, nargs="*", default=[])
    parser.add_argument("--projects", type=Path, help="Projects to draw from, instead of the six.")
    parser.add_argument("--files-per-size-band", type=int, default=FILES_PER_SIZE_BAND)
    parser.add_argument("--maximum-files-per-project", type=int, default=MAXIMUM_FILES_PER_PROJECT)
    args = parser.parse_args()
    args.corpus_directory.mkdir(parents=True, exist_ok=True)
    excluded_files = load_excluded_files(args.exclude)
    candidates = [
        candidate
        for project in load_source_projects(args.projects)
        for candidate in find_candidate_files(project, check_out(project, args.corpus_directory))
        if (project.name, candidate.path) not in excluded_files
    ]
    selected = select_evaluation_set(
        candidates, args.seed, args.files_per_size_band, args.maximum_files_per_project
    )
    evaluation_set = [
        describe(position, candidate, args.id_prefix)
        for position, candidate in enumerate(selected, start=args.first_id_number)
    ]
    args.output_file.write_text(json.dumps(evaluation_set, indent=2) + "\n")
    files_per_project = Counter(candidate.project.name for candidate in selected)
    print(f"{len(evaluation_set)} of {len(candidates)} candidate files: {dict(files_per_project)}")


if __name__ == "__main__":
    main()
