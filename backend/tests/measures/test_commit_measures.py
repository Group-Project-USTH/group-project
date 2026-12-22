import subprocess
from pathlib import Path

import pytest

from maintainability_lens.measures import (
    find_changed_python_files,
    find_fork_commit,
    find_renamed_python_files,
    measure_commit,
    measure_project,
    measure_working_tree,
)
from maintainability_lens.schemas import RenamedFile


def git(repository: Path, *arguments: str) -> str:
    identity = ["-c", "user.name=test", "-c", "user.email=test@example.com"]
    completed = subprocess.run(
        ["git", "-C", str(repository), *identity, *arguments],
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout.strip()


def commit_all(repository: Path, message: str) -> str:
    git(repository, "add", "-A")
    git(repository, "commit", "-q", "-m", message)
    return git(repository, "rev-parse", "HEAD")


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    repository = tmp_path / "repository"
    repository.mkdir()
    git(repository, "init", "-q", "-b", "main")
    (repository / "app.py").write_text("def f(x):\n    return x\n")
    (repository / "notes.md").write_text("notes\n")
    commit_all(repository, "base")
    return repository


def test_the_fork_commit_of_head_is_head(repository: Path) -> None:
    assert find_fork_commit(repository, "HEAD") == git(repository, "rev-parse", "HEAD")


def test_the_fork_commit_of_a_branch_is_where_head_left_it(repository: Path) -> None:
    fork = git(repository, "rev-parse", "HEAD")
    git(repository, "switch", "-q", "-c", "feature")
    (repository / "feature.py").write_text("def g(x):\n    return x\n")
    commit_all(repository, "feature")
    git(repository, "switch", "-q", "main")
    (repository / "later.py").write_text("def h(x):\n    return x\n")
    commit_all(repository, "later on main")
    git(repository, "switch", "-q", "feature")

    assert find_fork_commit(repository, "main") == fork


def test_an_unknown_base_is_a_clear_error(repository: Path) -> None:
    with pytest.raises(ValueError, match="no-such-branch"):
        find_fork_commit(repository, "no-such-branch")


def test_changed_python_files_include_uncommitted_and_new_files(repository: Path) -> None:
    base = git(repository, "rev-parse", "HEAD")
    (repository / "app.py").write_text("def f(x):\n    return x + 1\n")
    (repository / "staged.py").write_text("def s(x):\n    return x\n")
    git(repository, "add", "staged.py")
    (repository / "untracked.py").write_text("def u(x):\n    return x\n")
    (repository / "notes.md").write_text("more notes\n")

    assert find_changed_python_files(repository, base) == ["app.py", "staged.py", "untracked.py"]


def test_changed_python_files_are_relative_to_a_target_inside_the_repository(
    repository: Path,
) -> None:
    (repository / "backend" / "package").mkdir(parents=True)
    (repository / "backend" / "package" / "__init__.py").write_text("")
    base = commit_all(repository, "backend")
    (repository / "backend" / "package" / "core.py").write_text("def c(x):\n    return x\n")
    (repository / "app.py").write_text("def f(x):\n    return x + 1\n")

    assert find_changed_python_files(repository / "backend", base) == ["package/core.py"]


def test_renamed_python_files_include_moved_and_lightly_edited_ones(repository: Path) -> None:
    (repository / "long.py").write_text("".join(f"VALUE_{step} = {step}\n" for step in range(20)))
    base = commit_all(repository, "long")
    (repository / "package").mkdir()
    git(repository, "mv", "long.py", "package/longer.py")
    git(repository, "mv", "notes.md", "package/notes.md")
    with (repository / "package" / "longer.py").open("a") as moved_file:
        moved_file.write("ADDED = 1\n")
    (repository / "new.py").write_text("def n(x):\n    return x\n")
    git(repository, "add", "new.py")

    assert find_renamed_python_files(repository, base) == [
        RenamedFile(base_file="long.py", file="package/longer.py")
    ]


def test_renamed_python_files_are_relative_to_a_target_inside_the_repository(
    repository: Path,
) -> None:
    (repository / "backend").mkdir()
    (repository / "backend" / "before.py").write_text("def c(x):\n    return x * 2\n")
    base = commit_all(repository, "backend")
    git(repository, "mv", "backend/before.py", "backend/after.py")

    assert find_renamed_python_files(repository / "backend", base) == [
        RenamedFile(base_file="before.py", file="after.py")
    ]


def test_a_commit_is_measured_as_committed_not_as_in_the_working_tree(
    repository: Path,
) -> None:
    base = git(repository, "rev-parse", "HEAD")
    expected = measure_project(repository)
    (repository / "app.py").write_text("def f(x):\n    if x:\n        return 1\n    return x\n")
    (repository / "new.py").write_text("def n(x):\n    return x\n")

    assert measure_commit(repository, base) == expected


def test_a_commit_is_measured_within_a_target_inside_the_repository(repository: Path) -> None:
    (repository / "backend").mkdir()
    (repository / "backend" / "core.py").write_text("import app\n")
    (repository / "backend" / "app.py").write_text("def a(x):\n    return x\n")
    base = commit_all(repository, "backend")

    assert measure_commit(repository / "backend", base) == measure_project(repository / "backend")


def test_measuring_an_unknown_commit_is_a_clear_error(repository: Path) -> None:
    with pytest.raises(ValueError, match="git ls-tree failed"):
        measure_commit(repository, "0" * 40)


def test_a_base_that_looks_like_an_option_is_refused(repository: Path) -> None:
    with pytest.raises(ValueError, match="not a git revision"):
        find_fork_commit(repository, "--output=/tmp/x")


def test_a_commit_is_measured_with_the_files_its_gitattributes_keep_out_of_archives(
    repository: Path,
) -> None:
    (repository / ".gitattributes").write_text("tests export-ignore\napp.py export-subst\n")
    (repository / "app.py").write_text("def f(x):\n    return '$Format:%H$'\n")
    (repository / "tests").mkdir()
    (repository / "tests" / "test_app.py").write_text("def test_f():\n    assert True\n")
    base = commit_all(repository, "attributes")

    assert measure_commit(repository, base) == measure_project(repository)


def test_the_working_tree_is_measured_without_the_files_git_ignores(repository: Path) -> None:
    (repository / ".gitignore").write_text("generated/\n")
    commit_all(repository, "ignore generated code")
    (repository / "generated").mkdir()
    (repository / "generated" / "client.py").write_text("def generated(a):\n    return a\n")
    (repository / "new.py").write_text("def n(x):\n    return x\n")
    (repository / "app.py").write_text("def f(x):\n    return x + 1\n")

    measured_files = {measure.file for measure in measure_working_tree(repository).measures}

    assert measured_files == {"app.py", "new.py"}


def test_a_base_with_no_commit_in_common_is_a_clear_error(repository: Path) -> None:
    git(repository, "switch", "-q", "--orphan", "unrelated")
    (repository / "other.py").write_text("def o(x):\n    return x\n")
    commit_all(repository, "unrelated history")
    git(repository, "switch", "-q", "main")

    with pytest.raises(ValueError, match="unrelated and HEAD have no commit in common"):
        find_fork_commit(repository, "unrelated")


def test_a_working_tree_file_that_cannot_be_read_is_left_out(repository: Path) -> None:
    (repository / "secret.py").write_text("def hidden():\n    return 1\n")
    (repository / "secret.py").chmod(0)

    measured_files = {measure.file for measure in measure_working_tree(repository).measures}

    assert measured_files == {"app.py"}
