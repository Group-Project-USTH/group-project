import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

from maintainability_lens.measures import measure_source
from maintainability_lens.schemas import MeasureName

TOLERANCE = 0.10
NAME = r"`?(?P<name>[A-Za-z_][\w.]*)`?(?:\(\))?"
APPROXIMATELY = r"(?:about |around |roughly |nearly |almost |over |~|≈)?"
LINES = rf"{APPROXIMATELY}(?P<lines>\d+)[- ]lines?\b"
STATED_LENGTH_PATTERNS = (
    re.compile(rf"{NAME} (?:is|has|runs|spans|takes|at)(?: to| for)?(?: an?| one)? ?{LINES}"),
    re.compile(rf"{NAME} \({LINES}"),
    re.compile(rf"{LINES}(?: long)? (?:function |method )?{NAME}"),
)
FunctionLengths = dict[str, list[tuple[int, int]]]


def load_function_lengths(file: Path, relative_file: str) -> FunctionLengths:
    lengths: FunctionLengths = defaultdict(list)
    for measure in measure_source(file.read_text(encoding="utf-8"), relative_file) or []:
        if measure.name is MeasureName.FUNCTION_LINES_OF_CODE and measure.function:
            span = measure.line_end - measure.line_start + 1
            parts = measure.function.split(".")
            for start in range(len(parts)):
                lengths[".".join(parts[start:])].append((measure.value, span))
    return lengths


def find_stated_lengths(rationale: str) -> set[tuple[str, int]]:
    return {
        (match["name"].rstrip("."), int(match["lines"]))
        for pattern in STATED_LENGTH_PATTERNS
        for match in pattern.finditer(rationale)
    }


def find_checkout(checkouts: list[Path], project: str, commit: str) -> Path:
    folder = f"{project}-{commit[:12]}"
    return next(root / folder for root in checkouts if (root / folder).is_dir())


def main() -> None:
    settings = json.loads(Path(sys.argv[1]).read_text())
    checkouts = [Path(folder) for folder in settings["checkouts"]]
    for approach, findings_files in settings["findings"].items():
        errors, exact_count, run_count, examples = [], 0, 0, []
        for originals_file, findings_file in findings_files:
            originals = {
                original["file_id"]: original
                for original in json.loads(Path(originals_file).read_text())
            }
            lengths_by_file: dict[str, FunctionLengths] = {}
            for line in Path(findings_file).read_text().splitlines():
                run = json.loads(line)
                run_count += 1
                original = originals[run["file_id"]]
                if run["file_id"] not in lengths_by_file:
                    checkout = find_checkout(checkouts, original["project"], original["commit"])
                    lengths_by_file[run["file_id"]] = load_function_lengths(
                        checkout / original["path"], original["path"]
                    )
                lengths = lengths_by_file[run["file_id"]]
                stated_lengths = {
                    stated
                    for finding in run["findings"]
                    for stated in find_stated_lengths(finding["rationale"])
                }
                for name, stated in sorted(stated_lengths):
                    if len(lengths.get(name, [])) != 1:
                        continue
                    lines_of_code, span = lengths[name][0]
                    error = min(abs(stated - lines_of_code) / lines_of_code,
                                abs(stated - span) / span)  # fmt: skip
                    errors.append(error)
                    exact_count += stated in (lines_of_code, span)
                    examples.append((run["file_id"], name, stated, lines_of_code, span))
        within = sum(error <= TOLERANCE for error in errors) / len(errors)
        print(
            f"{approach}: {len(errors)} stated lengths in {run_count} Runs, median error "
            f"{statistics.median(errors):.1%}, within 10% {within:.1%}, "
            f"exact {exact_count / len(errors):.1%}, worst {max(errors):.0%}"
        )
        for example in examples[:: max(1, len(examples) // 12)]:
            print("   file, function, stated, lines of code, span:", *example)


if __name__ == "__main__":
    main()
