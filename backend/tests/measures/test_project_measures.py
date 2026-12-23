from pathlib import Path

import pytest

from maintainability_lens.measures import measure_project, measure_source
from maintainability_lens.schemas import Measure, MeasureName


def write_module(root: Path, relative_path: str, source: str) -> None:
    path = root / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source)


def test_function_with_one_if_has_cyclomatic_complexity_two(tmp_path: Path) -> None:
    write_module(tmp_path, "app.py", "def f(x):\n    if x:\n        return 1\n    return 0\n")

    measures = measure_project(tmp_path).measures

    assert (
        Measure(
            name=MeasureName.CYCLOMATIC_COMPLEXITY,
            value=2,
            function="f",
            file="app.py",
            line_start=1,
            line_end=4,
        )
        in measures
    )


def measure_values(root: Path, name: MeasureName) -> dict[str | None, int]:
    return {
        measure.function: measure.value
        for measure in measure_project(root).measures
        if measure.name is name
    }


ELIF = (
    "def f(x):\n    if x == 1:\n        return 1\n"
    "    elif x == 2:\n        return 2\n    return 0\n"
)
EXCEPT = "def f(x):\n    try:\n        return int(x)\n    except ValueError:\n        return 0\n"
COMPREHENSION_FILTER = "def f(xs):\n    return [x for x in xs if x]\n"
ASSERT = "def f(x):\n    assert x\n    return x\n"
MATCH_TWO_CASES = (
    "def f(x):\n    match x:\n        case 1:\n            return 1\n"
    "        case _:\n            return 0\n"
)
BOOLEAN_OPERATORS = "def f(a, b, c):\n    return a and b or c\n"


@pytest.mark.parametrize(
    ("source", "expected_complexity"),
    [
        pytest.param(ELIF, 3, id="elif-adds-a-branch"),
        pytest.param(EXCEPT, 2, id="except-adds-a-branch"),
        pytest.param(COMPREHENSION_FILTER, 3, id="comprehension-loop-and-filter-add-branches"),
        pytest.param(ASSERT, 1, id="assert-is-not-a-branch"),
        pytest.param(MATCH_TWO_CASES, 3, id="each-match-case-adds-a-branch"),
        pytest.param(BOOLEAN_OPERATORS, 3, id="each-boolean-operator-adds-a-branch"),
    ],
)
def test_cyclomatic_complexity_follows_the_lizard_definition(
    tmp_path: Path, source: str, expected_complexity: int
) -> None:
    write_module(tmp_path, "app.py", source)

    assert measure_values(tmp_path, MeasureName.CYCLOMATIC_COMPLEXITY) == {"f": expected_complexity}


def test_code_outside_functions_has_no_cyclomatic_complexity(tmp_path: Path) -> None:
    write_module(tmp_path, "script.py", "import sys\nif sys.argv:\n    print(1)\n")

    assert measure_values(tmp_path, MeasureName.CYCLOMATIC_COMPLEXITY) == {}


def test_function_lines_of_code_skip_comments_and_blank_lines(tmp_path: Path) -> None:
    write_module(tmp_path, "app.py", "def f(x):\n    # explain\n\n    return x\n")

    assert measure_values(tmp_path, MeasureName.FUNCTION_LINES_OF_CODE) == {"f": 2}


def test_consecutive_one_line_functions_are_all_measured(tmp_path: Path) -> None:
    write_module(tmp_path, "app.py", "def f(x): ...\ndef g(x): ...\ndef h(x): return x\n")

    assert measure_values(tmp_path, MeasureName.FUNCTION_LINES_OF_CODE) == {"f": 1, "g": 1, "h": 1}
    assert measure_values(tmp_path, MeasureName.CYCLOMATIC_COMPLEXITY) == {"f": 1, "g": 1, "h": 1}


def test_cognitive_complexity_adds_the_nesting_level(tmp_path: Path) -> None:
    write_module(
        tmp_path,
        "app.py",
        "def f(xs):\n    for x in xs:\n        if x:\n            print(x)\n",
    )

    assert measure_values(tmp_path, MeasureName.COGNITIVE_COMPLEXITY) == {"f": 3}


SAMPLE_PROJECT = Path(__file__).parents[1] / "fixtures" / "sample_project"


def test_sample_project_process_order_measures() -> None:
    process_order = {
        measure.name: measure
        for measure in measure_project(SAMPLE_PROJECT).measures
        if measure.function == "process_order"
    }

    assert {name: measure.value for name, measure in process_order.items()} == {
        MeasureName.CYCLOMATIC_COMPLEXITY: 7,
        MeasureName.COGNITIVE_COMPLEXITY: 8,
        MeasureName.FUNCTION_LINES_OF_CODE: 19,
        MeasureName.PARAMETER_COUNT: 1,
    }
    assert {(m.file, m.line_start, m.line_end) for m in process_order.values()} == {
        ("app.py", 6, 25)
    }


def test_files_in_subfolders_are_cited_relative_to_the_target(tmp_path: Path) -> None:
    write_module(tmp_path, "shop/orders/checkout.py", "def pay():\n    return 1\n")

    assert {measure.file for measure in measure_project(tmp_path).measures} == {
        "shop/orders/checkout.py"
    }


@pytest.mark.parametrize("folder", [".venv", ".tox", "venv", "__pycache__", "node_modules"])
def test_tooling_and_hidden_folders_are_not_measured(tmp_path: Path, folder: str) -> None:
    write_module(tmp_path, "app.py", "def mine():\n    return 1\n")
    write_module(tmp_path, f"{folder}/lib/vendored.py", "def theirs():\n    return 1\n")

    assert {measure.file for measure in measure_project(tmp_path).measures} == {"app.py"}


def test_a_virtual_environment_under_any_name_is_not_measured(tmp_path: Path) -> None:
    write_module(tmp_path, "app.py", "def mine():\n    return 1\n")
    write_module(tmp_path, "env/pyvenv.cfg", "home = /usr/bin\n")
    write_module(tmp_path, "env/lib/vendored.py", "def theirs():\n    return 1\n")

    assert {measure.file for measure in measure_project(tmp_path).measures} == {"app.py"}


def test_the_build_output_at_the_top_is_not_measured_but_a_package_named_build_is(
    tmp_path: Path,
) -> None:
    write_module(tmp_path, "build/lib/shop/core.py", "def copied():\n    return 1\n")
    write_module(tmp_path, "src/build/core.py", "def mine():\n    return 1\n")

    assert {measure.file for measure in measure_project(tmp_path).measures} == {"src/build/core.py"}


def test_a_broken_link_and_a_folder_named_like_a_module_are_skipped(tmp_path: Path) -> None:
    write_module(tmp_path, "app.py", "def mine():\n    return 1\n")
    (tmp_path / "gone.py").symlink_to(tmp_path / "missing.py")
    (tmp_path / "migrations.py").mkdir()

    project_measures = measure_project(tmp_path)

    assert {measure.file for measure in project_measures.measures} == {"app.py"}
    assert project_measures.unparsed_files == []


def test_a_file_that_cannot_be_read_is_reported_as_unparsed(tmp_path: Path) -> None:
    write_module(tmp_path, "app.py", "def mine():\n    return 1\n")
    write_module(tmp_path, "secret.py", "def hidden():\n    return 1\n")
    (tmp_path / "secret.py").chmod(0)

    project_measures = measure_project(tmp_path)

    assert project_measures.unparsed_files == ["secret.py"]
    assert {measure.file for measure in project_measures.measures} == {"app.py"}


def test_unparsable_file_is_listed_and_the_rest_is_still_measured(tmp_path: Path) -> None:
    write_module(tmp_path, "good.py", "def fine():\n    return 1\n")
    write_module(tmp_path, "broken.py", "def broken(:\n    return 1\n")

    project_measures = measure_project(tmp_path)

    assert project_measures.unparsed_files == ["broken.py"]
    assert {measure.file for measure in project_measures.measures} == {"good.py"}


DECORATED_METHOD = (
    "class Cart:\n"
    "    @staticmethod\n"
    "    def make(a):\n"
    "        if a:\n"
    "            return a\n"
    "        return None\n"
)


def test_every_measure_of_a_method_names_its_class_and_shares_one_line_range(
    tmp_path: Path,
) -> None:
    write_module(tmp_path, "cart.py", DECORATED_METHOD)

    assert {
        (measure.name, measure.function, measure.line_start, measure.line_end)
        for measure in measure_project(tmp_path).measures
        if measure.function is not None
    } == {
        (MeasureName.CYCLOMATIC_COMPLEXITY, "Cart.make", 3, 6),
        (MeasureName.FUNCTION_LINES_OF_CODE, "Cart.make", 3, 6),
        (MeasureName.COGNITIVE_COMPLEXITY, "Cart.make", 3, 6),
        (MeasureName.PARAMETER_COUNT, "Cart.make", 3, 6),
    }


NESTED_FUNCTION = "def outer(x):\n    def inner(y):\n        return y\n    return inner(x)\n"


def test_a_nested_function_is_named_after_its_enclosing_function(tmp_path: Path) -> None:
    write_module(tmp_path, "app.py", NESTED_FUNCTION)

    assert {
        measure.function
        for measure in measure_project(tmp_path).measures
        if measure.name is MeasureName.CYCLOMATIC_COMPLEXITY
    } == {"outer", "outer.inner"}


CONDITIONAL_DEFINITIONS = (
    "import sys\n"
    "if sys.platform == 'win32':\n"
    "    def home():\n"
    "        return 'C:'\n"
    "else:\n"
    "    def home():\n"
    "        return '/'\n"
    "try:\n"
    "    import ujson\n"
    "except ImportError:\n"
    "    def loads(text):\n"
    "        return text\n"
)


def test_functions_defined_inside_if_and_try_blocks_are_measured(tmp_path: Path) -> None:
    write_module(tmp_path, "compat.py", CONDITIONAL_DEFINITIONS)

    assert {
        (measure.function, measure.line_start)
        for measure in measure_project(tmp_path).measures
        if measure.name is MeasureName.COGNITIVE_COMPLEXITY
    } == {("home", 3), ("home", 6), ("loads", 11)}


OVERLOADED_FUNCTIONS = (
    "import typing as t\n"
    "from typing import overload\n"
    "\n"
    "@overload\n"
    "def parse(text: str, a: int, b: int, c: int, d: int) -> str: ...\n"
    "@overload\n"
    "def parse(text: bytes, a: int, b: int, c: int, d: int) -> bytes: ...\n"
    "def parse(text, *options):\n"
    "    return text\n"
    "\n"
    "class Reader:\n"
    "    @t.overload\n"
    "    async def read(self, size: int) -> str: ...\n"
    "    async def read(self, size=None):\n"
    "        return size\n"
)


def test_overload_stubs_are_not_measured_as_functions(tmp_path: Path) -> None:
    write_module(tmp_path, "parser.py", OVERLOADED_FUNCTIONS)

    assert {
        (measure.function, measure.line_start)
        for measure in measure_project(tmp_path).measures
        if measure.function is not None
    } == {("parse", 8), ("Reader.read", 14)}


OVERLOAD_DECORATOR_OF_ANOTHER_LIBRARY = (
    "from numba.extending import overload\n"
    "\n"
    "@overload(len)\n"
    "def length_of(value):\n"
    "    return lambda value: 1\n"
)


def test_a_function_registered_by_an_overload_call_is_measured(tmp_path: Path) -> None:
    write_module(tmp_path, "kernels.py", OVERLOAD_DECORATOR_OF_ANOTHER_LIBRARY)

    assert measure_values(tmp_path, MeasureName.PARAMETER_COUNT) == {"length_of": 1}


PARAMETER_SHAPES = (
    "class Cart:\n"
    "    def add(self, item, qty=1):\n"
    "        return item\n"
    "\n"
    "    @classmethod\n"
    "    def build(cls, items):\n"
    "        return cls()\n"
    "\n"
    "    @staticmethod\n"
    "    def make(a, b):\n"
    "        return a\n"
    "\n"
    "\n"
    "def fetch(url, /, *, timeout=3):\n"
    "    return url\n"
    "\n"
    "\n"
    "def forward(*args, **kwargs):\n"
    "    return args\n"
)


def test_parameter_count_skips_self_cls_and_the_bare_star(tmp_path: Path) -> None:
    write_module(tmp_path, "cart.py", PARAMETER_SHAPES)

    assert measure_values(tmp_path, MeasureName.PARAMETER_COUNT) == {
        "Cart.add": 2,
        "Cart.build": 1,
        "Cart.make": 2,
        "fetch": 2,
        "forward": 2,
    }


SCRIPT_WITH_DOCSTRING_AND_COMMENTS = (
    '"""Print the arguments.\n'
    "\n"
    'Run it from the shell."""\n'
    "\n"
    "import sys\n"
    "\n"
    "# one line per argument\n"
    "for argument in sys.argv:\n"
    "    print(argument)\n"
)


def test_file_lines_of_code_skip_docstrings_comments_and_blank_lines(tmp_path: Path) -> None:
    write_module(tmp_path, "script.py", SCRIPT_WITH_DOCSTRING_AND_COMMENTS)

    assert [
        measure
        for measure in measure_project(tmp_path).measures
        if measure.name is MeasureName.FILE_LINES_OF_CODE
    ] == [
        Measure(
            name=MeasureName.FILE_LINES_OF_CODE,
            value=3,
            function=None,
            file="script.py",
            line_start=1,
            line_end=9,
        )
    ]


def test_an_empty_file_has_zero_lines_of_code(tmp_path: Path) -> None:
    write_module(tmp_path, "pkg/__init__.py", "")

    assert measure_values_by_file(tmp_path, MeasureName.FILE_LINES_OF_CODE) == {
        "pkg/__init__.py": 0
    }


def measure_values_by_file(root: Path, name: MeasureName) -> dict[str, int]:
    return {
        measure.file: measure.value
        for measure in measure_project(root).measures
        if measure.name is name
    }


@pytest.mark.parametrize(
    ("relative_path", "is_test_code"),
    [
        pytest.param("test_app.py", True, id="test-prefix"),
        pytest.param("app_test.py", True, id="test-suffix"),
        pytest.param("conftest.py", True, id="pytest-conftest"),
        pytest.param("tests/helpers.py", True, id="inside-tests-folder"),
        pytest.param("shop/test/factories.py", True, id="inside-nested-test-folder"),
        pytest.param("tests.py", True, id="tests-module-at-the-root"),
        pytest.param("test.py", True, id="test-module-at-the-root"),
        pytest.param("app.py", False, id="production"),
        pytest.param("testing_tools.py", False, id="test-is-only-a-prefix-of-a-word"),
        pytest.param("latest.py", False, id="test-is-only-a-suffix-of-a-word"),
        pytest.param("contest/app.py", False, id="folder-name-only-ends-in-test"),
        pytest.param("jinja2/tests.py", False, id="a-module-named-tests-like-jinja2s"),
    ],
)
def test_measures_of_test_files_are_tagged_as_test_code(
    tmp_path: Path, relative_path: str, is_test_code: bool
) -> None:
    write_module(tmp_path, relative_path, "def check():\n    return 1\n")

    assert {measure.is_test_code for measure in measure_project(tmp_path).measures} == {
        is_test_code
    }


TOTAL_AS_FUNCTION = (
    "def total(items):\n"
    "    subtotal = 0\n"
    "    for item in items:\n"
    "        subtotal += item.price\n"
    "    tax = subtotal * 0.1\n"
    "    shipping = 5\n"
    "    return subtotal + tax + shipping\n"
)
TOTAL_AS_METHOD_WITH_A_COMMENT = (
    "class Cart:\n"
    "    def total(self, items):\n"
    "        subtotal = 0\n"
    "        for item in items:\n"
    "            subtotal += item.price\n"
    "\n"
    "        # ten percent\n"
    "        tax = subtotal * 0.1\n"
    "        shipping = 5\n"
    "        return subtotal + tax + shipping\n"
)


def test_a_six_line_block_copied_across_files_is_duplicated_in_both(tmp_path: Path) -> None:
    write_module(tmp_path, "orders.py", TOTAL_AS_FUNCTION)
    write_module(tmp_path, "cart.py", TOTAL_AS_METHOD_WITH_A_COMMENT)
    write_module(tmp_path, "unique.py", "def ping():\n    return 'pong'\n")

    assert measure_values_by_file(tmp_path, MeasureName.DUPLICATED_LINES) == {
        "orders.py": 6,
        "cart.py": 6,
        "unique.py": 0,
    }


def test_a_block_copied_only_into_a_test_file_is_not_duplicated_production_code(
    tmp_path: Path,
) -> None:
    write_module(tmp_path, "orders.py", TOTAL_AS_FUNCTION)
    write_module(tmp_path, "tests/test_orders.py", TOTAL_AS_FUNCTION)
    write_module(tmp_path, "tests/test_cart.py", TOTAL_AS_FUNCTION)

    assert measure_values_by_file(tmp_path, MeasureName.DUPLICATED_LINES) == {
        "orders.py": 0,
        "tests/test_orders.py": 7,
        "tests/test_cart.py": 7,
    }


def test_a_copied_block_shorter_than_six_lines_is_not_duplication(tmp_path: Path) -> None:
    five_line_body = "".join(TOTAL_AS_FUNCTION.splitlines(keepends=True)[1:6])
    write_module(tmp_path, "a.py", "def first(items):\n" + five_line_body)
    write_module(tmp_path, "b.py", "def second(items):\n" + five_line_body)

    assert measure_values_by_file(tmp_path, MeasureName.DUPLICATED_LINES) == {"a.py": 0, "b.py": 0}


def fan_in_of(root: Path, files: dict[str, str]) -> dict[str, int]:
    for relative_path, source in files.items():
        write_module(root, relative_path, source)
    return measure_values_by_file(root, MeasureName.FILE_FAN_IN)


def test_fan_in_counts_the_files_that_import_a_module(tmp_path: Path) -> None:
    assert fan_in_of(
        tmp_path,
        {
            "shop/__init__.py": "",
            "shop/pricing.py": "def price():\n    return 1\n",
            "shop/orders.py": "from shop.pricing import price\n",
            "shop/cart.py": "import shop.pricing\nimport json\n",
            "app.py": "from shop import orders\n",
        },
    ) == {
        "shop/__init__.py": 0,
        "shop/pricing.py": 2,
        "shop/orders.py": 1,
        "shop/cart.py": 0,
        "app.py": 0,
    }


def test_fan_in_follows_relative_imports(tmp_path: Path) -> None:
    assert (
        fan_in_of(
            tmp_path,
            {
                "pkg/__init__.py": "from .b import f\n",
                "pkg/a.py": "from .b import f\n",
                "pkg/b.py": "def f():\n    return 1\n",
                "pkg/c.py": "from . import b\n",
                "pkg/sub/__init__.py": "",
                "pkg/sub/d.py": "from ..b import f\n",
            },
        )["pkg/b.py"]
        == 4
    )


def test_fan_in_resolves_src_layout_and_script_style_imports(tmp_path: Path) -> None:
    assert fan_in_of(
        tmp_path,
        {
            "src/app/__init__.py": "",
            "src/app/config.py": "DEBUG = True\n",
            "src/app/main.py": "from app.config import DEBUG\n",
            "scripts/helpers.py": "def run():\n    return 1\n",
            "scripts/deploy.py": "from helpers import run\n",
            "tools/helpers.py": "def run():\n    return 2\n",
        },
    ) == {
        "src/app/__init__.py": 0,
        "src/app/config.py": 1,
        "src/app/main.py": 0,
        "scripts/helpers.py": 1,
        "scripts/deploy.py": 0,
        "tools/helpers.py": 0,
    }


def test_fan_in_follows_imports_through_folders_without_an_init_file(tmp_path: Path) -> None:
    assert fan_in_of(
        tmp_path,
        {
            "lib/tools.py": "def helper(x):\n    return x\n",
            "app/one.py": "from lib.tools import helper\n",
            "app/two.py": "import lib.tools\n",
            "app/three.py": "from lib import tools\n",
            "src/shop/pricing.py": "def price():\n    return 1\n",
            "src/shop/orders.py": "from shop.pricing import price\n",
        },
    ) == {
        "lib/tools.py": 3,
        "app/one.py": 0,
        "app/two.py": 0,
        "app/three.py": 0,
        "src/shop/pricing.py": 1,
        "src/shop/orders.py": 0,
    }


def test_fan_in_of_a_package_target_ignores_a_standard_library_import_named_like_its_module(
    tmp_path: Path,
) -> None:
    assert (
        fan_in_of(
            tmp_path,
            {
                "__init__.py": "",
                "json.py": "def dumps():\n    return ''\n",
                "tools/report.py": "import json\n",
            },
        )["json.py"]
        == 0
    )


def test_fan_in_counts_each_production_importer_once(tmp_path: Path) -> None:
    assert (
        fan_in_of(
            tmp_path,
            {
                "pricing.py": "def price():\n    return 1\n",
                "orders.py": (
                    "import pricing\nfrom pricing import price\n\n\ndef f():\n    import pricing\n"
                ),
                "tests/test_pricing.py": "from pricing import price\n",
            },
        )["pricing.py"]
        == 1
    )


def test_fan_in_of_a_package_measured_on_its_own_follows_imports_up_to_the_target(
    tmp_path: Path,
) -> None:
    assert (
        fan_in_of(
            tmp_path,
            {
                "__init__.py": "",
                "schemas.py": "class Measure:\n    pass\n",
                "measures/__init__.py": "",
                "measures/volume.py": (
                    "from ..schemas import Measure\nfrom ...outside import thing\n"
                ),
            },
        )["schemas.py"]
        == 1
    )


def test_fan_in_of_a_package_target_follows_imports_that_name_the_package(
    tmp_path: Path,
) -> None:
    package = tmp_path.name
    assert (
        fan_in_of(
            tmp_path,
            {
                "__init__.py": "",
                "messages.py": "class Message:\n    pass\n",
                "prompts/__init__.py": "",
                "prompts/chat.py": f"from {package}.messages import Message\n",
            },
        )["messages.py"]
        == 1
    )


def test_fan_in_ignores_a_standard_library_import_named_like_a_project_module(
    tmp_path: Path,
) -> None:
    assert (
        fan_in_of(
            tmp_path,
            {
                "utils/__init__.py": "",
                "utils/uuid.py": "def short_id():\n    return 'a'\n",
                "app.py": "from uuid import uuid4\n",
            },
        )["utils/uuid.py"]
        == 0
    )


def test_file_in_the_encoding_its_coding_line_declares_is_measured(tmp_path: Path) -> None:
    source = "# -*- coding: latin-1 -*-\ndef f(x):\n    return 'café' + x\n"
    (tmp_path / "latin.py").write_bytes(source.encode("latin-1"))

    project_measures = measure_project(tmp_path)

    lines_of_code = [
        measure.value
        for measure in project_measures.measures
        if measure.name is MeasureName.FILE_LINES_OF_CODE
    ]
    assert lines_of_code == [2]
    assert project_measures.unparsed_files == []


def test_file_that_cannot_be_decoded_is_reported_as_unparsed(tmp_path: Path) -> None:
    (tmp_path / "garbled.py").write_bytes(b"def f():\n    return '\xfa'\n")
    write_module(tmp_path, "fine.py", "def g(x):\n    return x\n")

    project_measures = measure_project(tmp_path)

    assert project_measures.unparsed_files == ["garbled.py"]


def test_units_in_a_file_with_a_non_utf8_coding_line_are_measured(tmp_path: Path) -> None:
    source = (
        "# -*- coding: big5 -*-\n"
        "def f(x):\n    if x:\n        return '\u4e2d\u6587'\n    return x\n"
    )
    (tmp_path / "chinese.py").write_bytes(source.encode("big5"))

    project_measures = measure_project(tmp_path)

    measured = {
        (measure.name, measure.value)
        for measure in project_measures.measures
        if measure.function == "f"
    }
    assert (MeasureName.CYCLOMATIC_COMPLEXITY, 2) in measured
    assert (MeasureName.COGNITIVE_COMPLEXITY, 1) in measured


def test_measure_source_gives_the_measures_measure_project_gives_for_that_file(
    tmp_path: Path,
) -> None:
    source = "def f(x, y):\n    if x:\n        return y\n    return x\n"
    (tmp_path / "app.py").write_text(source)

    assert measure_source(source, "app.py") == measure_project(tmp_path).measures[:5]


def test_measure_source_gives_nothing_for_code_that_does_not_parse() -> None:
    assert measure_source("def f(:\n", "app.py") is None


def test_module_state_and_hidden_dependencies_are_measured_only_where_present(
    tmp_path: Path,
) -> None:
    write_module(tmp_path, "store.py", "class Store:\n    pass\n")
    write_module(
        tmp_path,
        "app.py",
        "from store import Store\n\nSEEN = set()\n\n\n"
        "def remember(key):\n    SEEN.add(key)\n\n\n"
        "def open_store():\n    return Store()\n\n\n"
        "def plain(key):\n    return key\n",
    )

    assert measure_values(tmp_path, MeasureName.MODULE_STATE) == {"remember": 1}
    assert measure_values(tmp_path, MeasureName.HIDDEN_DEPENDENCIES) == {"open_store": 1}
