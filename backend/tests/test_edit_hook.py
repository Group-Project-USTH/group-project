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


def write_input(project: Path, file: str, original_file: str | None = None) -> str:
    return json.dumps(
        {
            "hook_event_name": "PostToolUse",
            "cwd": str(project),
            "tool_name": "Write",
            "tool_input": {"file_path": str(project / file), "content": ""},
            "tool_response": {
                "filePath": str(project / file),
                "type": "create" if original_file is None else "update",
                "originalFile": original_file,
            },
        }
    )


def apply_edit(project: Path, file: str, before: str, old_string: str, new_string: str) -> str:
    (project / file).parent.mkdir(parents=True, exist_ok=True)
    (project / file).write_text(before.replace(old_string, new_string, 1))
    return edit_input(project, file, old_string, new_string)


def apply_edit_with_original_file(
    project: Path, file: str, before: str, after: str, old_string: str, new_string: str
) -> str:
    (project / file).write_text(after)
    hook_input = json.loads(edit_input(project, file, old_string, new_string))
    hook_input["tool_response"] = {
        "filePath": str(project / file),
        "oldString": old_string,
        "newString": new_string,
        "originalFile": before,
        "replaceAll": False,
    }
    return json.dumps(hook_input)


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


def test_a_new_file_reports_every_function_at_high_risk(tmp_path: Path) -> None:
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


def test_rewriting_a_file_reports_only_what_the_rewrite_made_worse(tmp_path: Path) -> None:
    already_long = long_function("already_long", 35)
    (tmp_path / "app.py").write_text(already_long + "\n\n" + long_function("short", 35))

    hook_input = write_input(
        tmp_path, "app.py", original_file=already_long + "\n\n" + SHORT_FUNCTION
    )

    assert check_edit(hook_input) == (
        "maintainability-lens measured app.py after this edit:\n"
        "- short (lines 40-76): 37 lines of code, high risk for unit size (high is above 30)"
    )


def test_a_rewrite_without_the_original_file_is_ignored(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text(long_function("long", 35))
    hook_input = json.loads(write_input(tmp_path, "app.py"))
    hook_input["tool_response"]["type"] = "update"
    without_original_file = json.dumps(hook_input)
    del hook_input["tool_response"]

    assert check_edit(without_original_file) is None
    assert check_edit(json.dumps(hook_input)) is None


def test_an_edit_is_compared_with_the_original_file_when_its_new_text_appears_earlier(
    tmp_path: Path,
) -> None:
    shared_block = body_lines(20, start=100)
    first = "def first(x):\n" + shared_block + body_lines(15) + "    return x\n"
    second_tail = body_lines(15, start=200) + "    return x\n"
    before = first + "\n\ndef second(x):\n    y = 0\n" + second_tail
    after = first + "\n\ndef second(x):\n" + shared_block + second_tail

    hook_input = apply_edit_with_original_file(
        tmp_path, "app.py", before, after, "    y = 0\n", shared_block
    )

    assert check_edit(hook_input) == (
        "maintainability-lens measured app.py after this edit:\n"
        "- second (lines 40-76): 37 lines of code, high risk for unit size (high is above 30)"
    )


def test_an_edit_that_deletes_code_is_measured(tmp_path: Path) -> None:
    before = (
        "def first(x):\n" + body_lines(20) + "    return x\n\n\n"
        "def second(x):\n" + body_lines(20, start=20) + "    return x\n"
    )
    old_string = "    return x\n\n\ndef second(x):\n"

    hook_input = apply_edit_with_original_file(
        tmp_path, "app.py", before, before.replace(old_string, ""), old_string, ""
    )

    assert check_edit(hook_input) == (
        "maintainability-lens measured app.py after this edit:\n"
        "- first (lines 1-42): 42 lines of code, high risk for unit size (high is above 30)"
    )


def test_an_edit_to_a_file_that_did_not_parse_before_is_ignored(tmp_path: Path) -> None:
    before = long_function("long", 35) + "\n\ndef broken(x):\n    return (x\n"

    hook_input = apply_edit_with_original_file(
        tmp_path,
        "app.py",
        before,
        before.replace("return (x\n", "return (x)\n"),
        "    return (x\n",
        "    return (x)\n",
    )

    assert check_edit(hook_input) is None


def test_functions_sharing_a_name_keep_their_own_bands(tmp_path: Path) -> None:
    def method_body(count: int) -> str:
        return "".join(f"        y = {step}\n" for step in range(count))

    before = (
        "class Order:\n    @property\n    def total(self):\n"
        + method_body(65)
        + "        return 1\n\n    @total.setter\n    def total(self, value):\n"
        + method_body(35)
        + "        return None\n\n\n"
        + SHORT_FUNCTION
    )

    hook_input = apply_edit(tmp_path, "app.py", before, "    return x\n", "    return x + 1\n")

    assert check_edit(hook_input) is None
