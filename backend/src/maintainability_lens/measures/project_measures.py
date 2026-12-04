import os
from collections.abc import Iterator
from pathlib import Path

from maintainability_lens.measures.cognitive_complexity import measure_cognitive_complexity
from maintainability_lens.measures.duplication import measure_duplication
from maintainability_lens.measures.file_volume import measure_file_volume
from maintainability_lens.measures.function_measures import measure_functions
from maintainability_lens.measures.module_coupling import measure_module_coupling
from maintainability_lens.measures.parsed_file import ParsedFile, parse_file, parse_source
from maintainability_lens.measures.production_test_split import is_test_file
from maintainability_lens.measures.python_units import find_units
from maintainability_lens.measures.unit_interfacing import measure_unit_interfacing
from maintainability_lens.schemas import Measure, ProjectMeasures

NOT_PROJECT_FOLDERS = frozenset({"venv", "__pycache__", "node_modules", "site-packages"})
VIRTUAL_ENVIRONMENT_MARKER = "pyvenv.cfg"
# Why: `setup.py build` and older pip installs copy the package into build/ at the top.
TOP_LEVEL_BUILD_FOLDER = "build"


def is_project_folder(folder: Path, target: Path) -> bool:
    return (
        not folder.name.startswith(".")
        and folder.name not in NOT_PROJECT_FOLDERS
        and not (folder.name == TOP_LEVEL_BUILD_FOLDER and folder.parent == target)
        and not (folder / VIRTUAL_ENVIRONMENT_MARKER).is_file()
    )


def find_project_modules(target: Path) -> Iterator[Path]:
    modules: list[Path] = []
    for folder_name, subfolder_names, file_names in os.walk(target):
        folder = Path(folder_name)
        subfolder_names[:] = [
            name for name in subfolder_names if is_project_folder(folder / name, target)
        ]
        modules.extend(
            folder / name
            for name in file_names
            if name.endswith(".py") and (folder / name).is_file()
        )
    yield from sorted(modules)


def measure_file(parsed_file: ParsedFile) -> list[Measure]:
    source, relative_file = parsed_file.source, parsed_file.relative_file
    units = find_units(parsed_file.tree)
    return [
        *measure_functions(source, relative_file, units),
        *measure_cognitive_complexity(source, relative_file, units),
        *measure_unit_interfacing(relative_file, units),
        measure_file_volume(parsed_file),
    ]


def measure_source(source: str, relative_file: str) -> list[Measure] | None:
    parsed_file = parse_source(source, relative_file)
    return None if parsed_file is None else measure_file(parsed_file)


def measure_project(target: Path) -> ProjectMeasures:
    if not target.is_dir():
        raise NotADirectoryError(f"target is not a directory: {target}")
    parsed_files = []
    unparsed_files = []
    for path in find_project_modules(target):
        relative_file = path.relative_to(target).as_posix()
        parsed_file = parse_file(path, relative_file)
        if parsed_file is None:
            unparsed_files.append(relative_file)
        else:
            parsed_files.append(parsed_file)
    measures = [
        *(measure for parsed_file in parsed_files for measure in measure_file(parsed_file)),
        *measure_duplication(
            [
                parsed_file
                for parsed_file in parsed_files
                if not is_test_file(parsed_file.relative_file)
            ]
        ),
        *measure_duplication(
            [parsed_file for parsed_file in parsed_files if is_test_file(parsed_file.relative_file)]
        ),
        *measure_module_coupling(parsed_files, target.resolve().name),
    ]
    return ProjectMeasures(
        measures=[
            measure.model_copy(update={"is_test_code": is_test_file(measure.file)})
            for measure in measures
        ],
        unparsed_files=unparsed_files,
    )
