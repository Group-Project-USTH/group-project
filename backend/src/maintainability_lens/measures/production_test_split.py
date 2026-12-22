from pathlib import PurePosixPath

TEST_FOLDERS = frozenset({"test", "tests"})
# Why: only at the root, because packages ship modules with these names as production code,
# such as jinja2/tests.py and werkzeug/test.py.
ROOT_TEST_MODULES = frozenset({"test.py", "tests.py"})


def is_test_file(relative_file: str) -> bool:
    path = PurePosixPath(relative_file)
    return (
        relative_file in ROOT_TEST_MODULES
        or path.name == "conftest.py"
        or path.name.startswith("test_")
        or path.stem.endswith("_test")
        or any(folder in TEST_FOLDERS for folder in path.parts[:-1])
    )
