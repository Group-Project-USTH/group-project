import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import time
from collections.abc import Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from itertools import product
from pathlib import Path
from uuid import uuid4

from maintainability_lens.measures import is_test_file, measure_project
from maintainability_lens.ratings import compare_ratings
from maintainability_lens.schemas import ChangeScope, MeasureName, ProjectMeasures, RiskBand

REPOSITORY = Path(__file__).resolve().parent.parent
TASKS_FILE = REPOSITORY / "backend/evaluation/edit_check_tasks.json"
AUTHOR, WITHOUT_PLUGIN, WITH_PLUGIN = "author", "without-plugin", "with-plugin"
MODEL = "claude-opus-5-6"
MAXIMUM_BUDGET_USD = 3
TIMEOUT_SECONDS = 900
SUITE_TIMEOUT_SECONDS = 300
WORKER_COUNT = 3
SCORING_WORKER_COUNT = 6
REPORTED_BANDS = frozenset({RiskBand.HIGH, RiskBand.VERY_HIGH})
TOOLS = ["Read", "Grep", "Glob", "Edit", "Write", "Bash", "Skill", "ToolSearch"]
# Why: Claude Code lets Read, Grep and Glob work inside the project without a rule; naming them
# here would let Claude read the authors' changes elsewhere on the machine.
ALLOWED_TOOLS = [
    "Edit(./**)",
    "Skill",
    "ToolSearch",
    "Bash(python -m pytest:*)",
    "Bash(python -m tornado.test:*)",
]
PLUGIN_MCP_TOOLS = [
    "mcp__maintainability-lens",
    "mcp__plugin_maintainability-lens_maintainability-lens",
]
NOT_COMPARED = shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.egg-info")
FAILED_TEST = re.compile(r"^(?:FAILED|ERROR) (\S+)|^(?:FAIL|ERROR): \w+ \((\S+)\)", re.MULTILINE)
EDIT_CHECK_MESSAGE = "maintainability-lens measured"
WARNED_FUNCTION = re.compile(r"- (\S+) \(lines \d+-\d+\)")
Task = dict[str, object]
TestOutcome = tuple[bool, set[str]]


def load_tasks() -> list[Task]:
    return json.loads(TASKS_FILE.read_text())


def extract_commit(clone: Path, commit: str, folder: Path) -> None:
    folder.mkdir(parents=True)
    archive = subprocess.run(
        ["git", "-C", str(clone), "archive", commit], capture_output=True, check=True
    )
    subprocess.run(["tar", "x", "-C", str(folder)], input=archive.stdout, check=True)


def prepare_task(task: Task, clones: Path, output: Path) -> None:
    clone = clones / task["task"]
    start = output / "start" / task["task"]
    extract_commit(clone, f"{task['commit']}^", start)
    for test_file in task["test_files"]:
        content = subprocess.run(
            ["git", "-C", str(clone), "show", f"{task['commit']}:{test_file}"],
            capture_output=True,
            check=True,
        ).stdout
        (start / test_file).write_bytes(content)
    environment = output / "environments" / task["task"]
    subprocess.run(["uv", "venv", "-q", "--python", "3.12", str(environment)], check=True)
    subprocess.run(
        ["uv", "pip", "install", "-q", "--python", str(environment), *task["packages"]], check=True
    )


def prepare(clones: Path, output: Path, plugin_commit: str) -> None:
    for task in load_tasks():
        prepare_task(task, clones, output)
    extract_commit(REPOSITORY, plugin_commit, output / "plugin")
    # Why: the first uvx call builds the package, which can take longer than the hook's timeout.
    subprocess.run(
        ["uvx", "--from", str(output / "plugin/backend"), "maintainability-lens", "--help"],
        check=True,
        stdout=subprocess.DEVNULL,
    )


def build_environment(output: Path, task: Task) -> dict[str, str]:
    # Why: a Run started from inside Claude Code would inherit that session's settings, and a
    # token in the environment would replace the machine's login.
    inherited = {
        name: value
        for name, value in os.environ.items()
        if not name.startswith(("CLAUDE", "ANTHROPIC")) or name == "CLAUDE_CONFIG_DIR"
    }
    environment = output / "environments" / task["task"]
    return inherited | {
        "PATH": f"{environment / 'bin'}{os.pathsep}{inherited['PATH']}",
        "VIRTUAL_ENV": str(environment),
        "PYTHONDONTWRITEBYTECODE": "1",
    }


def build_request(task: Task) -> str:
    test_files = " ".join(task["test_files"])
    return (
        f"{task['request']}\n\n"
        f"The tests for this are already in {test_files}. Some fail now; all must pass when you "
        f"are done, and so must the rest of the project's tests. Run them with `python -m pytest "
        f"{test_files}` and `{task['suite_command']}`. Do not change existing tests. Finish the "
        "change without asking questions."
    )


def build_command(claude: str, approach: str, task: Task, output: Path) -> list[str]:
    has_plugin = approach == WITH_PLUGIN
    return [
        claude,
        "-p",
        build_request(task),
        "--model",
        MODEL,
        "--max-budget-usd",
        str(MAXIMUM_BUDGET_USD),
        *(["--plugin-dir", str(output / "plugin")] if has_plugin else []),
        "--setting-sources",
        "project,local",
        "--strict-mcp-config",
        "--mcp-config",
        '{"mcpServers": {}}',
        "--tools",
        ",".join(TOOLS),
        "--allowedTools",
        ",".join(ALLOWED_TOOLS + (PLUGIN_MCP_TOOLS if has_plugin else [])),
        "--no-session-persistence",
        "--output-format",
        "stream-json",
        "--include-hook-events",
        "--verbose",
    ]


def read_events(transcript: Path) -> Iterator[dict[str, object]]:
    for line in transcript.read_text(errors="replace").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            yield event


def describe_ending(transcript: Path, is_timed_out: bool) -> str:
    if is_timed_out:
        return "reached the time limit"
    results = [event for event in read_events(transcript) if event.get("type") == "result"]
    if results and results[-1].get("subtype") == "error_max_budget_usd":
        return "reached the budget limit"
    if results and results[-1].get("subtype") == "success" and not results[-1].get("is_error"):
        return "completed"
    return "technical failure"


def run_claude(
    claude: str, approach: str, task: Task, output: Path, run_folder: Path, project: Path
) -> str:
    transcript = run_folder / "transcript.jsonl"
    with transcript.open("wb") as stdout, (run_folder / "errors.txt").open("wb") as stderr:
        process = subprocess.Popen(
            build_command(claude, approach, task, output),
            cwd=project,
            env=build_environment(output, task),
            stdin=subprocess.DEVNULL,
            stdout=stdout,
            stderr=stderr,
            start_new_session=True,
        )
        try:
            process.wait(TIMEOUT_SECONDS)
            is_timed_out = False
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            is_timed_out = True
    return describe_ending(transcript, is_timed_out)


def run_once(
    claude: str, clones: Path, output: Path, approach: str, task: Task, repetition: int
) -> str:
    name = f"{task['task']}-{repetition}"
    run_folder = output / "runs" / approach / name
    if (run_folder / "run.json").exists():
        return f"{approach} {name}: already recorded"
    if run_folder.exists():
        run_folder.rename(run_folder.with_name(f"{name}-unfinished-{time.time_ns()}"))
    if approach == AUTHOR:
        extract_commit(clones / task["task"], task["commit"], run_folder / "project")
        ending = "completed"
    else:
        # Why: Claude sees its folder's path, which must not say which Approach this is.
        project = output / "projects" / uuid4().hex[:8] / task["task"]
        shutil.copytree(output / "start" / task["task"], project, symlinks=True)
        run_folder.mkdir(parents=True)
        ending = run_claude(claude, approach, task, output, run_folder, project)
        shutil.move(project, run_folder / "project")
    if ending != "technical failure":
        (run_folder / "run.json").write_text(json.dumps({"ending": ending}))
    return f"{approach} {name}: {ending}"


def run(claude: str, clones: Path, output: Path, approach: str, repetition_count: int) -> None:
    if approach != AUTHOR and (output / "runs" / AUTHOR).exists():
        raise SystemExit("Claude could read the authors' changes: use another output folder")
    with ThreadPoolExecutor(WORKER_COUNT) as executor:
        runs = [
            executor.submit(run_once, claude, clones, output, approach, task, repetition)
            for repetition, task in product(range(1, repetition_count + 1), load_tasks())
        ]
        for finished_run in runs:
            print(finished_run.result(), flush=True)


def run_tests(output: Path, task: Task, project: Path, command: str) -> TestOutcome:
    try:
        completed = subprocess.run(
            command.split(),
            cwd=project,
            env=build_environment(output, task),
            capture_output=True,
            text=True,
            errors="replace",
            timeout=SUITE_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return False, {"the tests did not finish"}
    text = f"{completed.stdout}\n{completed.stderr}"
    failed_tests = {name for names in FAILED_TEST.findall(text) for name in names if name}
    if completed.returncode != 0 and not failed_tests:
        failed_tests = {"the tests did not run"}
    return completed.returncode == 0, failed_tests


def count_functions(measures: ProjectMeasures) -> int:
    return len(measures.find_production_units_measured_by(MeasureName.FUNCTION_LINES_OF_CODE))


def find_new_high_risk_functions(start: ProjectMeasures, current: ProjectMeasures) -> list[str]:
    scope = ChangeScope(base="start", base_commit="start", changed_files=[], renamed_files=[])
    changes: dict[str, list[str]] = {}
    for unit in compare_ratings(start, current, scope).worsened_units:
        if unit.band in REPORTED_BANDS:
            changes.setdefault(f"{unit.file}:{unit.function}:{unit.line_start}", []).append(
                f"{unit.system_property.value} {unit.base_value} to {unit.value}"
            )
    return [f"{function} ({', '.join(values)})" for function, values in sorted(changes.items())]


def restore_tests(start: Path, project: Path) -> None:
    for path in start.rglob("*.py"):
        relative_file = path.relative_to(start)
        if is_test_file(relative_file.as_posix()):
            (project / relative_file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, project / relative_file)


def write_difference(start: Path, project: Path, difference_file: Path) -> int:
    difference = (
        subprocess.run(
            ["git", "diff", "--no-index", "--no-color", str(start), str(project)],
            capture_output=True,
            text=True,
            errors="replace",
        )
        .stdout.replace(str(start), "/start")
        .replace(str(project), "/project")
    )
    difference_file.write_text(difference)
    added_line_count = 0
    is_production_python = False
    for line in difference.splitlines():
        if line.startswith("+++ "):
            file = line.removeprefix("+++ b/project/")
            is_production_python = file.endswith(".py") and not is_test_file(file)
        elif line.startswith("+") and is_production_python:
            added_line_count += 1
    return added_line_count


def read_transcript(transcript: Path) -> dict[str, object]:
    if not transcript.exists():
        return {}
    warnings: list[list[str]] = []
    plugin_tool_uses: list[str] = []
    result: dict[str, object] = {}
    for event in read_events(transcript):
        text = json.dumps(event)
        if event.get("type") == "result":
            result = event
        elif "hook" in str(event.get("subtype")) and EDIT_CHECK_MESSAGE in text:
            warnings.append(sorted(set(WARNED_FUNCTION.findall(text))))
        elif event.get("type") == "assistant":
            plugin_tool_uses += [
                block["name"]
                for block in event["message"]["content"]
                if block.get("type") == "tool_use" and "maintainability-lens" in json.dumps(block)
            ]
    return {
        "edit_check_warnings": warnings,
        "plugin_tool_uses": plugin_tool_uses,
        "cost_usd": result.get("total_cost_usd"),
        "duration_seconds": round(result.get("duration_ms", 0) / 1000),
    }


def score_run(
    output: Path, task: Task, run_folder: Path, starting_suite: Future[TestOutcome]
) -> dict[str, object]:
    start = output / "start" / task["task"]
    scored = run_folder / "scored"
    if scored.exists():
        shutil.rmtree(scored)
    shutil.copytree(run_folder / "project", scored, symlinks=True, ignore=NOT_COMPARED)
    restore_tests(start, scored)
    added_line_count = write_difference(start, scored, run_folder / "difference.patch")
    start_measures, measures = measure_project(start), measure_project(scored)
    has_passed_task_tests, _ = run_tests(
        output, task, scored, " ".join(["python -m pytest", *task["test_files"]])
    )
    _, suite_failures = run_tests(output, task, scored, task["suite_command"])
    new_failures = sorted(suite_failures - starting_suite.result()[1])
    return {
        "approach": run_folder.parent.name,
        "run": run_folder.name,
        **json.loads((run_folder / "run.json").read_text()),
        "new_high_risk_functions": find_new_high_risk_functions(start_measures, measures),
        "has_passed_tests": has_passed_task_tests and not new_failures,
        "new_failures": new_failures,
        "lines_added": added_line_count,
        "functions_added": count_functions(measures) - count_functions(start_measures),
        **read_transcript(run_folder / "transcript.jsonl"),
    }


def score(output: Path) -> None:
    tasks = {task["task"]: task for task in load_tasks()}
    with ThreadPoolExecutor(SCORING_WORKER_COUNT) as executor:
        starting_suites = {
            name: executor.submit(
                run_tests, output, task, output / "start" / name, task["suite_command"]
            )
            for name, task in tasks.items()
        }
        scored_runs = []
        for run_file in sorted(output.glob("runs/*/*/run.json")):
            name = run_file.parent.name.rsplit("-", 1)[0]
            scored_runs.append(
                executor.submit(
                    score_run, output, tasks[name], run_file.parent, starting_suites[name]
                )
            )
        scores = [scored_run.result() for scored_run in scored_runs]
    (output / "scores.json").write_text(json.dumps(scores, indent=1))
    print(json.dumps(scores, indent=1))
    for approach in sorted({entry["approach"] for entry in scores}):
        entries = [entry for entry in scores if entry["approach"] == approach]
        print(
            f"{approach}: {len(entries)} Runs, "
            f"{sum(len(entry['new_high_risk_functions']) for entry in entries)} new high-risk "
            f"functions in {sum(bool(entry['new_high_risk_functions']) for entry in entries)} "
            f"Runs, tests passed in {sum(entry['has_passed_tests'] for entry in entries)}"
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["prepare", "run", "score"])
    parser.add_argument("--clones", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--approach", choices=[AUTHOR, WITHOUT_PLUGIN, WITH_PLUGIN])
    parser.add_argument("--repetitions", type=int, default=2)
    parser.add_argument("--claude", default="claude")
    parser.add_argument("--plugin-commit", default="HEAD")
    arguments = parser.parse_args()
    clones, output = arguments.clones.resolve(), arguments.output.resolve()
    if arguments.step == "prepare":
        prepare(clones, output, arguments.plugin_commit)
    elif arguments.step == "score":
        score(output)
    elif arguments.approach is None:
        parser.error("run needs --approach")
    else:
        run(arguments.claude, clones, output, arguments.approach, arguments.repetitions)


if __name__ == "__main__":
    main()
