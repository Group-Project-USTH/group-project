import json
from pathlib import Path

from maintainability_lens.edit_hook import check_edit

SHORT_FUNCTION = "def short(x):\n    return x\n"


def body_lines(count: int, start: int = 0) -> str:
    return "".join(f"    x = x + {step}\n" for step in range(start, start + count))


def long_function(name: str, body_line_count: int) -> str:
    return f"def {name}(x):\n" + body_lines(body_line_count) + "    return x\n"


def edit_input(project: Path, file: str, old_string: str, new_string: str) -> str:
    return json.dumps(
        {
            "hook_event_name": "PostToolUse",
            "cwd": str(project),
            "tool_name": "Edit",
            "tool_input": {
                "file_path": str(project / file),
                "old_string": old_string,
                "new_string": new_string,
                "replace_all": False,
            },
        }
    )


def write_input(project: Path, file: str) -> str:
    return json.dumps(
        {
            "hook_event_name": "PostToolUse",
            "cwd": str(project),
            "tool_name": "Write",
            "tool_input": {"file_path": str(project / file), "content": ""},
        }
    )


def apply_edit(project: Path, file: str, before: str, old_string: str, new_string: str) -> str:
    (project / file).parent.mkdir(parents=True, exist_ok=True)
    (project / file).write_text(before.replace(old_string, new_string, 1))
    return edit_input(project, file, old_string, new_string)


def test_an_edit_that_makes_a_function_high_risk_is_reported(tmp_path: Path) -> None:
    hook_input = apply_edit(
        tmp_path, "app.py", SHORT_FUNCTION, "    return x\n", body_lines(35) + "    return x\n"
    )

    assert check_edit(hook_input) == (
        "maintainability-lens measured app.py after this edit:\n"
        "- short (lines 1-37): 37 lines of code, high risk for unit size (high is above 30)"
    )


def test_an_edit_that_leaves_an_existing_problem_as_it_was_is_not_reported(
    tmp_path: Path,
) -> None:
    before = long_function("already_long", 35) + "\n\n" + SHORT_FUNCTION

    hook_input = apply_edit(
        tmp_path, "app.py", before, "    return x\n\n\n", "    return x\n\n\n\n"
    )

    assert check_edit(hook_input) is None


def test_an_edit_that_moves_a_function_to_a_worse_band_is_reported(tmp_path: Path) -> None:
    before = long_function("already_long", 35)

    hook_input = apply_edit(
        tmp_path, "app.py", before, "    return x\n", body_lines(30, start=35) + "    return x\n"
    )

    assert check_edit(hook_input) == (
        "maintainability-lens measured app.py after this edit:\n"
        "- already_long (lines 1-67): 67 lines of code, very high risk for unit size "
        "(very high is above 60)"
    )


def test_a_written_file_reports_every_function_at_high_risk(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text(
        long_function("long", 35) + "\n\ndef wide(a, b, c, d, e, f, g):\n    return a\n"
    )

    assert check_edit(write_input(tmp_path, "app.py")) == (
        "maintainability-lens measured app.py after this edit:\n"
        "- long (lines 1-37): 37 lines of code, high risk for unit size (high is above 30)\n"
        "- wide (lines 40-41): 7 parameters, very high risk for unit interfacing "
        "(very high is above 6)"
    )


def test_files_that_are_not_python_production_code_are_ignored(tmp_path: Path) -> None:
    (tmp_path / "notes.md").write_text(long_function("long", 35))
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_app.py").write_text(long_function("test_long", 35))

    assert check_edit(write_input(tmp_path, "notes.md")) is None
    assert check_edit(write_input(tmp_path, "tests/test_app.py")) is None


def test_an_edit_that_does_not_parse_is_ignored(tmp_path: Path) -> None:
    hook_input = apply_edit(tmp_path, "app.py", SHORT_FUNCTION, "    return x\n", "    return (\n")

    assert check_edit(hook_input) is None


def test_an_edit_whose_new_text_is_no_longer_in_the_file_is_ignored(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text(long_function("long", 35))

    hook_input = edit_input(tmp_path, "app.py", "    return y\n", "    return z\n")

    assert check_edit(hook_input) is None


def test_a_file_that_no_longer_exists_is_ignored(tmp_path: Path) -> None:
    assert check_edit(write_input(tmp_path, "gone.py")) is None


def test_an_edit_applied_everywhere_reports_each_function_it_grew(tmp_path: Path) -> None:
    before = SHORT_FUNCTION.replace("short", "first") + "\n\n" + SHORT_FUNCTION
    grown = body_lines(35) + "    return x\n"
    (tmp_path / "app.py").write_text(before.replace("    return x\n", grown))
    hook_input = json.loads(edit_input(tmp_path, "app.py", "    return x\n", grown))
    hook_input["tool_input"]["replace_all"] = True

    assert check_edit(json.dumps(hook_input)) == (
        "maintainability-lens measured app.py after this edit:\n"
        "- first (lines 1-37): 37 lines of code, high risk for unit size (high is above 30)\n"
        "- short (lines 40-76): 37 lines of code, high risk for unit size (high is above 30)"
    )


def test_a_function_with_several_problems_lists_size_complexity_then_interfacing(
    tmp_path: Path,
) -> None:
    (tmp_path / "app.py").write_text(
        "def busy(a, b, c, d, e, f, g):\n" + body_lines(35) + "    return a\n"
    )

    assert check_edit(write_input(tmp_path, "app.py")) == (
        "maintainability-lens measured app.py after this edit:\n"
        "- busy (lines 1-37): 37 lines of code, high risk for unit size (high is above 30)\n"
        "- busy (lines 1-37): 7 parameters, very high risk for unit interfacing "
        "(very high is above 6)"
    )
