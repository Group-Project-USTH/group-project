from pathlib import Path
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from maintainability_lens.measures import (
    ProjectMeasureCache,
    scope_to_file,
    summarise_worst_functions,
)
from maintainability_lens.ratings import profile_file, rate_project
from maintainability_lens.schemas import (
    FileProfile,
    ProjectMeasures,
    ProjectMeasureSummary,
    ProjectRatings,
)

DEFAULT_FUNCTION_LIMIT = 20

server = MCPServer("maintainability-lens")
project_measure_cache = ProjectMeasureCache()

FILE_DESCRIPTION = (
    "One Python file, relative to `target` with forward slashes. Duplication and fan-in are "
    "still counted against the whole project."
)
FileArgument = Annotated[str | None, Field(description=FILE_DESCRIPTION)]
RequiredFileArgument = Annotated[str, Field(description=FILE_DESCRIPTION)]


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
        "parameter count) for the Python functions under `target`, an absolute directory "
        "path. Returns every Measure of "
        "the `function_limit` functions with the highest cyclomatic complexity, the number of "
        "functions measured, and files that could not be parsed. With `file`, only that "
        "file's functions."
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
        "complexity, unit interfacing), its lines of code, duplicated lines, and fan-in with "
        "its band, plus the Ratings of the whole project as context."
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


def serve() -> None:
    server.run("stdio")
