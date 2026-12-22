import ast
import io
import json
import re
import subprocess
import sys
import tempfile
import tokenize
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from maintainability_lens.measures import measure_project
from maintainability_lens.ratings.risk_profiles import (
    UNIT_COMPLEXITY_BAND_LIMITS,
    UNIT_INTERFACING_BAND_LIMITS,
    UNIT_SIZE_BAND_LIMITS,
)
from maintainability_lens.schemas import MeasureName

RADON = ("uvx", "--python", "3.12", "radon@6.0.1", "cc", "--json")
RUFF_PARAMETERS = (
    "ruff", "check", "--isolated", "--no-cache", "--exit-zero", "--select", "PLR0913",
    "--ignore-noqa", "--config", "lint.pylint.max-args=0",
    "--config", "lint.dummy-variable-rgx='^$'", "--output-format", "json",
)  # fmt: skip
WORKER_COUNT = 6
HIGH_BAND_STARTS_ABOVE = {
    MeasureName.CYCLOMATIC_COMPLEXITY: UNIT_COMPLEXITY_BAND_LIMITS[1],
    MeasureName.PARAMETER_COUNT: UNIT_INTERFACING_BAND_LIMITS[1],
    MeasureName.FUNCTION_LINES_OF_CODE: UNIT_SIZE_BAND_LIMITS[1],
}
COMPARISONS = {
    "cyclomatic complexity, radon": MeasureName.CYCLOMATIC_COMPLEXITY,
    "parameters, ruff": MeasureName.PARAMETER_COUNT,
    "lines of code, tokenizer": MeasureName.FUNCTION_LINES_OF_CODE,
    "lines of code, tokenizer without docstrings": MeasureName.FUNCTION_LINES_OF_CODE,
}
LAYOUT_TOKENS = frozenset(
    {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT}
)
FunctionPlace = tuple[str, int]
Pair = tuple[str, FunctionPlace, int, int | None]


def read_radon(project: Path, files: list[str]) -> dict[FunctionPlace, int]:
    # Why: radon reads the pyproject.toml of the folder it runs in, and crashes on authlib's.
    with tempfile.TemporaryDirectory() as empty_folder:
        output = subprocess.run(
            [*RADON, *(str(project / file) for file in files)],
            cwd=empty_folder,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    complexities = {}
    for path, blocks in json.loads(output).items():
        file = str(Path(path).relative_to(project))
        pending = list(blocks) if isinstance(blocks, list) else []
        while pending:
            block = pending.pop()
            pending += [*block.get("methods", []), *block.get("closures", [])]
            if block["type"] != "class":
                complexities[(file, block["lineno"])] = block["complexity"]
    return complexities


def read_ruff(project: Path, files: list[str]) -> dict[FunctionPlace, int]:
    output = subprocess.run(
        [*RUFF_PARAMETERS, *files], cwd=project, capture_output=True, text=True, check=True
    ).stdout
    return {
        (str(Path(entry["filename"]).relative_to(project)), entry["location"]["row"]): int(
            re.search(r"\((\d+) > 0\)", entry["message"])[1]
        )
        for entry in json.loads(output)
        if entry["code"] == "PLR0913"
    }


def find_code_lines(source: str) -> set[int]:
    return {
        line
        for token in tokenize.generate_tokens(io.StringIO(source).readline)
        if token.type not in LAYOUT_TOKENS
        for line in range(token.start[0], token.end[0] + 1)
    }


def find_docstring_lines(node: ast.FunctionDef | ast.AsyncFunctionDef) -> set[int]:
    if ast.get_docstring(node) is None:
        return set()
    return set(range(node.body[0].lineno, node.body[0].end_lineno + 1))


def read_functions(
    project: Path, files: list[str]
) -> tuple[dict[FunctionPlace, int], dict[FunctionPlace, int], set[FunctionPlace]]:
    lines_of_code, lines_without_docstrings, with_star_parameters = {}, {}, set()
    for file in files:
        source = (project / file).read_text(encoding="utf-8-sig")
        code_lines = find_code_lines(source)
        functions = [
            node
            for node in ast.walk(ast.parse(source))
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
        ]
        docstring_lines = set().union(*map(find_docstring_lines, functions))
        for node in functions:
            place = (file, node.lineno)
            function_lines = code_lines.intersection(range(node.lineno, node.end_lineno + 1))
            lines_of_code[place] = len(function_lines)
            lines_without_docstrings[place] = len(function_lines - docstring_lines)
            if node.args.vararg or node.args.kwarg:
                with_star_parameters.add(place)
    return lines_of_code, lines_without_docstrings, with_star_parameters


def compare_project(project: Path) -> dict[str, list[Pair]]:
    ours: dict[MeasureName, dict[FunctionPlace, int]] = defaultdict(dict)
    for measure in measure_project(project).measures:
        if measure.name in HIGH_BAND_STARTS_ABOVE and not measure.is_test_code:
            ours[measure.name][(measure.file, measure.line_start)] = measure.value
    files = sorted({file for values in ours.values() for file, _ in values})
    lines_of_code, lines_without_docstrings, with_star_parameters = read_functions(project, files)
    stated_parameters = read_ruff(project, files)
    others = {
        "cyclomatic complexity, radon": read_radon(project, files),
        "parameters, ruff": {
            place: stated_parameters.get(place, 0)
            for place in ours[MeasureName.PARAMETER_COUNT]
            if place not in with_star_parameters
        },
        "lines of code, tokenizer": lines_of_code,
        "lines of code, tokenizer without docstrings": lines_without_docstrings,
    }
    return {
        label: [
            (project.name, place, value, others[label].get(place))
            for place, value in ours[name].items()
        ]
        for label, name in COMPARISONS.items()
    }


def main() -> None:
    output_file, *project_folders = sys.argv[1:]
    projects = [Path(folder).resolve() for folder in project_folders]
    with ProcessPoolExecutor(WORKER_COUNT) as executor:
        comparisons = list(executor.map(compare_project, projects))
    recorded = {}
    for label, name in COMPARISONS.items():
        limit = HIGH_BAND_STARTS_ABOVE[name]
        all_pairs = [pair for comparison in comparisons for pair in comparison[label]]
        pairs = [pair for pair in all_pairs if pair[3] is not None]
        equal_count = sum(ours == other for *_, ours, other in pairs)
        either = [pair for pair in pairs if max(pair[2], pair[3]) > limit]
        both_count = sum(min(pair[2], pair[3]) > limit for pair in either)
        recorded[label] = all_pairs
        print(f"{label}: {len(pairs)} functions ({len(all_pairs) - len(pairs)} not compared)")
        print(f"  equal: {equal_count / len(pairs):.1%}")
        print(f"  high or very high on either side: {len(either)}, on both: {both_count}")
        print(f"  share on both: {both_count / len(either):.1%}")
    Path(output_file).write_text(json.dumps(recorded))


if __name__ == "__main__":
    main()
