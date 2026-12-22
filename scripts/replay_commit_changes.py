import argparse
import ast
import json
import subprocess
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from pathlib import Path

from maintainability_lens.measures import find_renamed_python_files, is_test_file, measure_source
from maintainability_lens.ratings import compare_ratings
from maintainability_lens.schemas import ChangeScope, ProjectMeasures, RatingChanges, RiskBand

COMMITS_PER_PROJECT = 20
WORKER_COUNT = 7
REPORTED_BANDS = frozenset({RiskBand.HIGH, RiskBand.VERY_HIGH})
Commit = tuple[Path, str]


def run_git(project: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", "-C", str(project), *arguments], capture_output=True, check=True
    ).stdout.decode(errors="replace")


def list_changed_production_files(project: Path, commit: str) -> list[str]:
    changed = run_git(
        project, "diff", "--name-only", "--no-renames", "-z", f"{commit}^", commit
    ).split("\0")
    return [file for file in changed if file.endswith(".py") and not is_test_file(file)]


def renames_production_file(project: Path, commit: str) -> bool:
    return any(
        not is_test_file(renamed.base_file) and not is_test_file(renamed.file)
        for renamed in find_renamed_python_files(project, f"{commit}^..{commit}")
    )


def find_commits(project: Path, skipped_count: int, is_only_renaming_commits: bool) -> list[Commit]:
    commits: list[Commit] = []
    passed_count = 0
    for line in run_git(project, "rev-list", "--no-merges", "--parents", "HEAD").splitlines():
        commit, *parents = line.split()
        if not parents or not list_changed_production_files(project, commit):
            continue
        passed_count += 1
        if passed_count <= skipped_count:
            continue
        if not is_only_renaming_commits or renames_production_file(project, commit):
            commits.append((project, commit))
        if len(commits) == COMMITS_PER_PROJECT:
            break
    return commits


def read_file_at(project: Path, commit: str, file: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(project), "show", f"{commit}:{file}"], capture_output=True, check=False
    )
    return completed.stdout.decode(errors="replace") if completed.returncode == 0 else ""


def measure_files_at(project: Path, commit: str, files: list[str]) -> ProjectMeasures:
    return ProjectMeasures(
        measures=[
            measure
            for file in files
            for measure in measure_source(read_file_at(project, commit, file), file) or []
        ]
    )


def dump_functions(source: str) -> dict[int, str]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return {}
    dumps = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            name, node.name = node.name, ""
            dumps[node.lineno] = ast.dump(node)
            node.name = name
    return dumps


def dump_changed_functions(
    project: Path, commit: str, files: list[str]
) -> dict[tuple[str, int], str]:
    return {
        (file, line): dump
        for file in files
        for line, dump in dump_functions(read_file_at(project, commit, file)).items()
    }


def find_unchanged_functions(
    project: Path, commit: str, changes: RatingChanges
) -> set[tuple[str, int]]:
    current = dump_changed_functions(project, commit, changes.changed_files)
    base = Counter(dump_changed_functions(project, f"{commit}^", changes.changed_files).values())
    counts = Counter(current.values())
    return {place for place, dump in current.items() if counts[dump] <= base[dump]}


def replay_commit(commit_place: Commit) -> dict[str, object]:
    project, commit = commit_place
    base_commit = run_git(project, "rev-parse", f"{commit}^").strip()
    changed_files = list_changed_production_files(project, commit)
    changes = compare_ratings(
        measure_files_at(project, base_commit, changed_files),
        measure_files_at(project, commit, changed_files),
        ChangeScope(
            base="parent",
            base_commit=base_commit,
            changed_files=changed_files,
            renamed_files=find_renamed_python_files(project, f"{base_commit}..{commit}"),
        ),
    )
    reported = [unit for unit in changes.worsened_units if unit.band in REPORTED_BANDS]
    unchanged = find_unchanged_functions(project, commit, changes) if reported else set()
    functions = {}
    for unit in reported:
        entry = functions.setdefault(
            f"{unit.file}:{unit.line_start}",
            {
                "function": unit.function,
                "is_only_moved": (unit.file, unit.line_start) in unchanged,
                "changes": [],
            },
        )
        entry["changes"].append(
            [unit.system_property, unit.base_value, unit.value, unit.base_band, unit.band]
        )
    return {
        "project": project.name,
        "commit": commit,
        "functions": functions,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output_file", type=Path)
    parser.add_argument("projects", type=Path, nargs="+")
    parser.add_argument("--skip-newest-commits", type=int, default=0)
    parser.add_argument("--only-renaming-commits", action="store_true")
    arguments = parser.parse_args()
    projects = [folder.resolve() for folder in arguments.projects]
    with ProcessPoolExecutor(WORKER_COUNT) as executor:
        found_commits = executor.map(
            find_commits,
            projects,
            repeat(arguments.skip_newest_commits),
            repeat(arguments.only_renaming_commits),
        )
        commits = [commit for found in found_commits for commit in found]
        replays = list(executor.map(replay_commit, commits, chunksize=5))
    arguments.output_file.write_text(json.dumps(replays, indent=1))
    functions = [entry for replay in replays for entry in replay["functions"].values()]
    moved_count = sum(entry["is_only_moved"] for entry in functions)
    reporting_count = sum(bool(replay["functions"]) for replay in replays)
    print(f"commits: {len(replays)}, with a report: {reporting_count}")
    print(f"functions reported: {len(functions)}, only moved or renamed: {moved_count}")


if __name__ == "__main__":
    main()
