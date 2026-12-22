import asyncio
import subprocess
from pathlib import Path
from typing import Any

from mcp import Client

from maintainability_lens.mcp_server import server
from maintainability_lens.measures import measure_project

SAMPLE = Path(__file__).parent / "fixtures" / "sample_project"


def call_tool(arguments: dict[str, Any], tool: str = "measure_project") -> Any:
    async def call() -> Any:
        async with Client(server) as client:
            return await client.call_tool(tool, arguments)

    return asyncio.run(call())


def test_measure_tool_returns_the_same_measures_as_measure_project() -> None:
    result = call_tool({"target": str(SAMPLE)})

    assert not result.is_error
    expected = measure_project(SAMPLE).model_dump(mode="json")
    function_measures = [measure for measure in expected["measures"] if measure["function"]]
    assert result.structured_content["measures"] == function_measures
    assert result.structured_content["function_count"] == 3
    assert result.structured_content["unparsed_files"] == []


def test_measure_tool_keeps_only_the_most_complex_functions() -> None:
    result = call_tool({"target": str(SAMPLE), "function_limit": 1})

    measures = result.structured_content["measures"]
    assert {(measure["function"], measure["name"]) for measure in measures} == {
        ("process_order", "cyclomatic_complexity"),
        ("process_order", "function_lines_of_code"),
        ("process_order", "cognitive_complexity"),
        ("process_order", "parameter_count"),
    }
    assert result.structured_content["function_count"] == 3


def write_units_with_hidden_dependencies(target: Path) -> None:
    (target / "app.py").write_text(
        "import os\nimport subprocess\nimport time\n\nLOG = []\n\n\n"
        "def branchy(x):\n    if x:\n        return 1\n    return 0\n\n\n"
        "def record(line):\n    LOG.append(line)\n    return time.time()\n\n\n"
        "def build_runner():\n    return subprocess.run(['ls']), os.getenv('A'), time.time()\n"
    )
    (target / "test_app.py").write_text(
        "import time\n\n\ndef test_now():\n    assert time.time()\n"
    )


def test_measure_tool_lists_production_units_with_the_most_hidden_dependencies_first(
    tmp_path: Path,
) -> None:
    write_units_with_hidden_dependencies(tmp_path)

    summary = call_tool({"target": str(tmp_path)}).structured_content

    assert [(unit["function"], unit["value"]) for unit in summary["units_with_module_state"]] == [
        ("record", 1)
    ]
    assert [
        (unit["function"], unit["value"], unit["is_constructor_or_factory"])
        for unit in summary["units_with_hidden_dependencies"]
    ] == [("build_runner", 3, True), ("record", 1, False)]
    assert all("is_constructor_or_factory" not in measure for measure in summary["measures"])


def test_measure_tool_caps_the_unit_lists_at_the_function_limit(tmp_path: Path) -> None:
    write_units_with_hidden_dependencies(tmp_path)

    summary = call_tool({"target": str(tmp_path), "function_limit": 1}).structured_content

    assert {measure["function"] for measure in summary["measures"]} == {"branchy"}
    assert [unit["function"] for unit in summary["units_with_hidden_dependencies"]] == [
        "build_runner"
    ]


def test_measure_tool_reports_a_missing_target_as_an_error(tmp_path: Path) -> None:
    result = call_tool({"target": str(tmp_path / "nope")})

    assert result.is_error


def test_measure_tool_leaves_out_file_measures_even_for_a_function_on_line_one(
    tmp_path: Path,
) -> None:
    (tmp_path / "app.py").write_text("def f(x):\n    if x:\n        return 1\n    return 0\n")

    result = call_tool({"target": str(tmp_path), "function_limit": 1})

    assert {measure["function"] for measure in result.structured_content["measures"]} == {"f"}


def test_rate_tool_rates_each_characteristic_from_the_rated_system_properties() -> None:
    result = call_tool({"target": str(SAMPLE)}, tool="rate_project")

    assert not result.is_error
    ratings = result.structured_content
    assert {
        entry["characteristic"]: (entry["rating"], entry["is_partial"])
        for entry in ratings["characteristic_ratings"]
    } == {
        "modularity": ("++", True),
        "reusability": ("o", False),
        "analysability": ("o", False),
        "modifiability": ("++", False),
        "testability": ("++", True),
    }
    assert (ratings["production_lines_of_code"], ratings["test_lines_of_code"]) == (22, 3)
    assert ratings["duplicated_percentage"] == 0.0


def test_rate_tool_lists_the_files_with_the_most_duplication_and_fan_in(tmp_path: Path) -> None:
    block = "".join(f"value_{index} = {index}\n" for index in range(6))
    (tmp_path / "copy_a.py").write_text(block)
    (tmp_path / "copy_b.py").write_text(block + "import copy_a\n")
    (tmp_path / "unique.py").write_text("import copy_a\n")

    ratings = call_tool({"target": str(tmp_path)}, tool="rate_project").structured_content

    assert [
        (measure["file"], measure["value"]) for measure in ratings["most_duplicated_files"]
    ] == [("copy_a.py", 6), ("copy_b.py", 6)]
    assert [(measure["file"], measure["value"]) for measure in ratings["highest_fan_in_files"]] == [
        ("copy_a.py", 2)
    ]


def test_rate_tool_reports_a_missing_target_as_an_error(tmp_path: Path) -> None:
    assert call_tool({"target": str(tmp_path / "nope")}, tool="rate_project").is_error


def test_profile_tool_counts_a_files_duplication_and_fan_in_against_its_whole_project(
    tmp_path: Path,
) -> None:
    block = "".join(f"value_{index} = {index}\n" for index in range(6))
    (tmp_path / "copy_a.py").write_text(block)
    (tmp_path / "copy_b.py").write_text(block + "import copy_a\n")
    (tmp_path / "unique.py").write_text("import copy_a\n")

    file_profile = call_tool(
        {"target": str(tmp_path), "file": "copy_a.py"}, tool="profile_file"
    ).structured_content

    assert file_profile["lines_of_code"] == 6
    assert file_profile["duplicated_lines"] == 6
    assert (file_profile["fan_in"], file_profile["fan_in_band"]) == (2, "low")
    assert "rating" not in file_profile


def test_profile_tool_reports_a_file_outside_the_project_as_an_error(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("def f(x):\n    return x\n")

    result = call_tool({"target": str(tmp_path), "file": "missing.py"}, tool="profile_file")

    assert result.is_error
    assert "missing.py" in result.content[0].text


def test_profile_tool_reports_an_unparsed_file_as_an_error(tmp_path: Path) -> None:
    (tmp_path / "broken.py").write_text("def broken(:\n")

    result = call_tool({"target": str(tmp_path), "file": "broken.py"}, tool="profile_file")

    assert result.is_error
    assert "could not be parsed" in result.content[0].text


def test_rate_tool_rates_whole_projects_only() -> None:
    async def list_tools() -> Any:
        async with Client(server) as client:
            return await client.list_tools()

    tools = {tool.name: tool for tool in asyncio.run(list_tools()).tools}

    assert "file" not in tools["rate_project"].input_schema["properties"]
    assert tools["profile_file"].input_schema["required"] == ["target", "file"]


def test_rate_tool_tells_the_model_why_a_target_is_rejected(tmp_path: Path) -> None:
    result = call_tool({"target": str(tmp_path / "nope")}, tool="rate_project")

    assert "not a directory" in result.content[0].text


def test_measure_tool_with_a_file_returns_only_that_files_functions(tmp_path: Path) -> None:
    (tmp_path / "first.py").write_text("def f(x):\n    if x:\n        return 1\n    return 0\n")
    (tmp_path / "second.py").write_text("def g(x):\n    return x\n\n\ndef h(x):\n    return x\n")

    result = call_tool({"target": str(tmp_path), "file": "second.py"})

    assert {measure["function"] for measure in result.structured_content["measures"]} == {"g", "h"}
    assert result.structured_content["function_count"] == 2


def test_tools_see_a_file_edited_between_two_calls(tmp_path: Path) -> None:
    app = tmp_path / "app.py"
    app.write_text("def f(x):\n    return x\n")
    call_tool({"target": str(tmp_path)})

    app.write_text("def f(x, y):\n    return x + y\n")
    result = call_tool({"target": str(tmp_path)})

    [parameter_count] = [
        measure
        for measure in result.structured_content["measures"]
        if measure["name"] == "parameter_count"
    ]
    assert parameter_count["value"] == 2


def commit_project(project: Path, files: dict[str, str]) -> None:
    git = ["git", "-C", str(project), "-c", "user.name=test", "-c", "user.email=test@example.com"]
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    for file, source in files.items():
        (project / file).write_text(source)
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "base"], check=True)


def test_rate_changes_lists_what_uncommitted_work_made_worse(tmp_path: Path) -> None:
    commit_project(tmp_path, {"app.py": "def grow(x):\n    return x\n"})
    body = "".join(f"    x = x + {step}\n" for step in range(40))
    (tmp_path / "app.py").write_text(f"def grow(x):\n{body}    return x\n")
    (tmp_path / "new.py").write_text("def wide(a, b, c, d, e, f, g):\n    return a\n")

    result = call_tool({"target": str(tmp_path)}, tool="rate_changes")

    assert not result.is_error
    changes = result.structured_content
    assert changes["base"] == "HEAD"
    assert changes["changed_files"] == ["app.py", "new.py"]
    assert [
        (unit["function"], unit["system_property"], unit["base_band"], unit["band"])
        for unit in changes["worsened_units"]
    ] == [
        ("wide", "unit_interfacing", None, "very_high"),
        ("grow", "unit_size", "low", "high"),
    ]


def test_rate_changes_follows_a_renamed_file(tmp_path: Path) -> None:
    commit_project(tmp_path, {"before.py": "def wide(a, b, c, d, e, f, g):\n    return a\n"})
    subprocess.run(["git", "-C", str(tmp_path), "mv", "before.py", "after.py"], check=True)

    result = call_tool({"target": str(tmp_path)}, tool="rate_changes")

    assert not result.is_error
    changes = result.structured_content
    assert changes["renamed_files"] == [{"base_file": "before.py", "file": "after.py"}]
    assert changes["worsened_units"] == []
    assert changes["removed_units"] == []


def test_rate_changes_reports_an_unknown_base_as_an_error(tmp_path: Path) -> None:
    commit_project(tmp_path, {"app.py": "def f(x):\n    return x\n"})

    result = call_tool({"target": str(tmp_path), "base": "no-such-branch"}, tool="rate_changes")

    assert result.is_error
    assert "no-such-branch" in result.content[0].text


def test_rate_changes_reports_a_folder_outside_git_as_an_error(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("def f(x):\n    return x\n")

    result = call_tool({"target": str(tmp_path)}, tool="rate_changes")

    assert result.is_error
    assert "git" in result.content[0].text


def test_rate_changes_leaves_out_files_git_ignores(tmp_path: Path) -> None:
    commit_project(tmp_path, {"app.py": "def f(x):\n    return x\n", ".gitignore": "generated/\n"})
    (tmp_path / "generated").mkdir()
    (tmp_path / "generated" / "client.py").write_text(
        "def generated(a, b, c, d, e, f, g):\n    return a\n"
    )

    result = call_tool({"target": str(tmp_path)}, tool="rate_changes")

    assert not result.is_error
    assert result.structured_content["changed_files"] == []
    assert result.structured_content["worsened_units"] == []
