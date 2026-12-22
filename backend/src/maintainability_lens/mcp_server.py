from functools import lru_cache
from pathlib import Path
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from maintainability_lens.measures import (
    ProjectMeasureCache,
    find_changed_python_files,
    find_fork_commit,
    find_renamed_python_files,
    measure_commit,
    measure_working_tree,
    scope_to_file,
    summarise_worst_functions,
)
from maintainability_lens.ratings import compare_ratings, profile_file, rate_project
from maintainability_lens.schemas import (
    ChangeScope,
    FileProfile,
    ProjectMeasures,
    ProjectMeasureSummary,
    ProjectRatings,
    RatingChanges,
)

DEFAULT_FUNCTION_LIMIT = 20
DEFAULT_COMMIT_LIMIT = 4

server = MCPServer("maintainability-lens")
project_measure_cache = ProjectMeasureCache()
working_tree_cache = ProjectMeasureCache(measure=measure_working_tree)
measure_commit_once = lru_cache(maxsize=DEFAULT_COMMIT_LIMIT)(measure_commit)

COUNTED_MEASURES_DESCRIPTION = (
    "Module state counts the module-level lists, dicts, sets and bytearrays (or names rebound "
    "through `global`) that some function mutates and this function reads or writes. Hidden "
    "dependencies counts what the function obtains itself instead of receiving: instances of "
    "classes from other production modules of the project (not exceptions, dataclasses, enums, "
    "named tuples, typed dicts or pydantic models), the standard library's network and process "
    "clients (`subprocess`, `socket`, ...), the clock, the environment, and module-level objects "
    "of other production modules; `is_constructor_or_factory` marks `__init__` and factories. "
    "Both lists hold production functions only, with the highest count first. Neither Measure "
    "has a risk band or a Rating."
)
FILE_DESCRIPTION = (
    "One Python file, relative to `target` with forward slashes. Duplication and fan-in are "
    "still counted against the whole project."
)
FileArgument = Annotated[str | None, Field(description=FILE_DESCRIPTION)]
RequiredFileArgument = Annotated[str, Field(description=FILE_DESCRIPTION)]
BaseArgument = Annotated[
    str,
    Field(
        description=(
            "A git revision such as `main`, `origin/main` or `HEAD~3`. Changes are counted "
            "from where the current HEAD left it (`git merge-base`), so `HEAD` gives the "
            "uncommitted work and `origin/main` gives the whole branch."
        )
    ),
]


def measure_scope(target: str, file: str | None) -> ProjectMeasures:
    try:
        project_measures = project_measure_cache.measure(Path(target))
        return project_measures if file is None else scope_to_file(project_measures, file)
    except (NotADirectoryError, ValueError) as error:
        raise ToolError(str(error)) from error


@server.tool(
    name="measure_project",
    description=(
        "Compute Measures (cyclomatic complexity, cognitive complexity, lines of code, "
        "parameter count, module state, hidden dependencies) for the Python functions "
        "under `target`, an absolute directory path. Returns every Measure of "
        "the `function_limit` functions with the highest cyclomatic complexity, the number of "
        "functions measured, up to `function_limit` functions each with module state or "
        "hidden dependencies, and files that could not be parsed. With `file`, only that "
        "file's functions. " + COUNTED_MEASURES_DESCRIPTION
    ),
)
def measure_target(
    target: str,
    function_limit: Annotated[int, Field(ge=1)] = DEFAULT_FUNCTION_LIMIT,
    file: FileArgument = None,
) -> ProjectMeasureSummary:
    return summarise_worst_functions(measure_scope(target, file), function_limit)


@server.tool(
    name="rate_project",
    description=(
        "Rate the maintainability of the Python project under `target`, an absolute directory "
        "path. Returns a Rating (++, +, o, -, --) per ISO/IEC 25010 Characteristic, averaged "
        "from the System properties that have one; `is_partial` and `missing` say which "
        "System properties are not measured. Also returns each System property's Rating with "
        "its threshold source, the Risk profiles, production and test lines "
        "of code, the duplicated percentage, the production files with the most duplicated "
        "lines and the highest fan-in, and files that could not be parsed. Test code is left "
        "out of every Rating. For one file, use `profile_file`."
    ),
)
def rate_target(target: str) -> ProjectRatings:
    return rate_project(measure_scope(target, None))


@server.tool(
    name="profile_file",
    description=(
        "Profile one Python file of the project under `target`, an absolute directory path. "
        "A file has too few units for a Rating of its own, so this returns its Risk profiles, "
        "each function outside the low risk band with its Measure and band (unit size, unit "
        "complexity, unit interfacing), each function with module state or hidden "
        "dependencies, its lines of code, duplicated lines, and fan-in with "
        "its band, plus the Ratings of the whole project as context. "
        + COUNTED_MEASURES_DESCRIPTION
    ),
)
def profile_target(target: str, file: RequiredFileArgument) -> FileProfile:
    project_measures = measure_scope(target, None)
    try:
        return profile_file(
            file, scope_to_file(project_measures, file), rate_project(project_measures)
        )
    except ValueError as error:
        raise ToolError(str(error)) from error


@server.tool(
    name="rate_changes",
    description=(
        "Compare the Python project under `target`, an absolute directory path in a git "
        "repository, as it is now (uncommitted and untracked files included, files git "
        "ignores left out) with how it was at `base`. Returns each Characteristic's and System "
        "property's Rating before and after, the duplicated percentage before and after, the "
        "changed Python files, those git detects as renamed (their functions are compared with "
        "those of the old file), every production function whose risk band for unit size, unit "
        "complexity or unit interfacing got worse or better (with both values and bands), the "
        "functions outside the low band at `base` that are gone (removed, renamed or moved to "
        "another file), "
        "and the files whose fan-in moved to a worse band. Test code is left out."
    ),
)
def rate_changes_target(target: str, base: BaseArgument = "HEAD") -> RatingChanges:
    project = Path(target)
    try:
        current_measures = working_tree_cache.measure(project)
        base_commit = find_fork_commit(project, base)
        changed_files = find_changed_python_files(project, base_commit)
        renamed_files = find_renamed_python_files(project, base_commit)
        base_measures = measure_commit_once(project.resolve(), base_commit)
    except ValueError as error:
        raise ToolError(str(error)) from error
    change_scope = ChangeScope(
        base=base,
        base_commit=base_commit,
        changed_files=changed_files,
        renamed_files=renamed_files,
    )
    return compare_ratings(base_measures, current_measures, change_scope)


def serve() -> None:
    server.run("stdio")
