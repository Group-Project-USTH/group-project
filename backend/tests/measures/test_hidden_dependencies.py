import pytest

from maintainability_lens.measures.hidden_dependencies import (
    measure_hidden_dependencies,
)
from maintainability_lens.measures.parsed_file import ParsedFile, parse_source
from maintainability_lens.measures.project_definitions import ProjectDefinitions
from maintainability_lens.measures.python_units import find_units
from maintainability_lens.measures.unit_scope import find_unit_scope
from maintainability_lens.schemas import Measure, MeasureName

GATEWAY = "class Gateway:\n    def charge(self, amount):\n        return amount\n"


def parse_project(sources: dict[str, str]) -> list[ParsedFile]:
    parsed_files = [parse_source(source, file) for file, source in sources.items()]
    assert all(parsed_file is not None for parsed_file in parsed_files)
    return [parsed_file for parsed_file in parsed_files if parsed_file is not None]


def measure(sources: dict[str, str]) -> list[Measure]:
    parsed_files = parse_project(sources)
    project_definitions = ProjectDefinitions(parsed_files, "shop")
    return [
        measure
        for parsed_file in parsed_files
        for measure in measure_hidden_dependencies(
            parsed_file.relative_file,
            [find_unit_scope(unit) for unit in find_units(parsed_file.tree)],
            project_definitions,
        )
    ]


def hidden_dependencies_by_function(sources: dict[str, str]) -> dict[str | None, int]:
    return {measure.function: measure.value for measure in measure(sources)}


def with_checkout(definitions: str, body: str) -> dict[str, str]:
    return {
        "models.py": definitions,
        "checkout.py": f"from models import Gateway\n\n\ndef pay(amount):\n{body}\n",
    }


def test_a_project_class_instantiated_in_a_function_body_is_counted() -> None:
    sources = {
        "gateway.py": GATEWAY,
        "checkout.py": (
            "from gateway import Gateway\n\n\n"
            "def pay(amount):\n    return Gateway().charge(amount)\n"
        ),
    }

    assert measure(sources) == [
        Measure(
            name=MeasureName.HIDDEN_DEPENDENCIES,
            value=1,
            function="pay",
            file="checkout.py",
            line_start=4,
            line_end=5,
        )
    ]


def test_the_same_class_received_as_a_parameter_is_not_counted() -> None:
    sources = {
        "gateway.py": GATEWAY,
        "checkout.py": (
            "from gateway import Gateway\n\n\n"
            "def pay(amount, gateway: Gateway):\n    return gateway.charge(amount)\n\n\n"
            "def pay_with(amount, Gateway):\n    return Gateway().charge(amount)\n"
        ),
    }

    assert hidden_dependencies_by_function(sources) == {}


def test_open_is_the_units_own_file_io_and_is_not_counted() -> None:
    sources = {
        "report.py": (
            "def save(text):\n    with open('out.txt', 'w') as file:\n        file.write(text)\n"
        )
    }

    assert hidden_dependencies_by_function(sources) == {}


@pytest.mark.parametrize(
    "source",
    [
        pytest.param(
            "import subprocess\n\n\ndef run():\n    subprocess.run(['ls'])\n", id="module"
        ),
        pytest.param("import subprocess as sp\n\n\ndef run():\n    sp.Popen(['ls'])\n", id="alias"),
        pytest.param("from socket import socket\n\n\ndef run():\n    socket()\n", id="from-import"),
        pytest.param(
            "import http.client\n\n\ndef run():\n    http.client.HTTPSConnection('h')\n",
            id="dotted",
        ),
        pytest.param(
            "def run():\n    from urllib import request\n    request.urlopen('u')\n",
            id="local-import",
        ),
    ],
)
def test_a_standard_library_client_is_counted_however_it_is_imported(source: str) -> None:
    assert hidden_dependencies_by_function({"client.py": source}) == {"run": 1}


@pytest.mark.parametrize(
    "source",
    [
        pytest.param("import datetime\n\n\ndef run():\n    datetime.datetime.now()\n", id="now"),
        pytest.param(
            "from datetime import datetime\n\n\ndef run():\n    datetime.utcnow()\n", id="utc"
        ),
        pytest.param("from datetime import date\n\n\ndef run():\n    date.today()\n", id="today"),
        pytest.param("import time\n\n\ndef run():\n    time.time_ns()\n", id="time-ns"),
        pytest.param("import os\n\n\ndef run():\n    return os.environ['HOME']\n", id="environ"),
        pytest.param("import os\n\n\ndef run():\n    return os.environ.get('HOME')\n", id="get"),
        pytest.param(
            "from os import getenv\n\n\ndef run():\n    return getenv('HOME')\n", id="getenv"
        ),
        pytest.param(
            "from os import environ\n\n\ndef run():\n    return dict(environ)\n", id="name"
        ),
    ],
)
def test_a_read_of_the_clock_or_the_environment_is_counted(source: str) -> None:
    assert hidden_dependencies_by_function({"ambient.py": source}) == {"run": 1}


def test_the_clock_and_the_environment_are_one_dependency_each() -> None:
    source = (
        "import os\nimport time\nfrom datetime import datetime\n\n\n"
        "def stamp():\n    return time.time(), datetime.now(), os.getenv('A'), os.environ['B']\n"
    )

    assert hidden_dependencies_by_function({"ambient.py": source}) == {"stamp": 2}


def test_a_clock_passed_in_is_not_counted() -> None:
    source = "import time\n\n\ndef stamp(clock=time.time):\n    return clock()\n"

    assert hidden_dependencies_by_function({"ambient.py": source}) == {}


def test_an_instance_bound_at_the_top_of_another_project_module_is_counted() -> None:
    sources = {
        "settings.py": "import confuse\n\nconfig = confuse.LazyConfig('app')\n",
        "plugin.py": (
            "from settings import config\nimport settings\n\n\n"
            "def bucket():\n    return config['bucket'].get()\n\n\n"
            "def other():\n    return settings.config['other']\n"
        ),
    }

    assert hidden_dependencies_by_function(sources) == {"bucket": 1, "other": 1}


@pytest.mark.parametrize(
    "binding",
    [
        pytest.param("config = 'literal'", id="constant-literal"),
        pytest.param("def config():\n    return 1", id="function"),
        pytest.param("class config:\n    pass", id="class"),
        pytest.param("import json as config", id="module"),
        pytest.param("from typing import TypeVar\n\nconfig = TypeVar('config')", id="type"),
    ],
)
def test_a_top_level_name_that_is_not_an_instance_is_not_counted(binding: str) -> None:
    sources = {
        "settings.py": binding + "\n",
        "plugin.py": "from settings import config\n\n\ndef read():\n    return config\n",
    }

    assert hidden_dependencies_by_function(sources) == {}


def test_an_instance_of_the_same_module_is_not_counted() -> None:
    source = (
        GATEWAY
        + "\n\ngateway = Gateway()\n\n\ndef pay(amount):\n    return gateway.charge(amount)\n"
    )

    assert hidden_dependencies_by_function({"checkout.py": source}) == {}


def test_a_class_instantiated_inside_a_raise_is_not_counted() -> None:
    sources = with_checkout(GATEWAY, "    raise RuntimeError(Gateway())")

    assert hidden_dependencies_by_function(sources) == {}


def test_the_same_class_instantiated_outside_the_raise_is_counted() -> None:
    body = "    if amount < 0:\n        raise RuntimeError(Gateway())\n    return Gateway()"

    assert hidden_dependencies_by_function(with_checkout(GATEWAY, body)) == {"pay": 1}


@pytest.mark.parametrize(
    "definitions",
    [
        pytest.param("class Gateway(Exception):\n    pass\n", id="exception"),
        pytest.param(
            "class Base(ValueError):\n    pass\n\n\nclass Gateway(Base):\n    pass\n",
            id="exception-through-a-project-class",
        ),
        pytest.param(
            "from dataclasses import dataclass\n\n\n@dataclass\nclass Gateway:\n    amount: int\n",
            id="dataclass",
        ),
        pytest.param(
            "import dataclasses\n\n\n@dataclasses.dataclass(frozen=True)\nclass Gateway:\n"
            "    amount: int\n",
            id="dataclass-call",
        ),
        pytest.param(
            "from typing import NamedTuple\n\n\nclass Gateway(NamedTuple):\n    amount: int\n",
            id="named-tuple",
        ),
        pytest.param("import enum\n\n\nclass Gateway(enum.IntEnum):\n    ONE = 1\n", id="enum"),
        pytest.param(
            "from typing import TypedDict\n\n\nclass Gateway(TypedDict):\n    amount: int\n",
            id="typed-dict",
        ),
        pytest.param(
            "from pydantic import BaseModel\n\n\nclass Base(BaseModel):\n    pass\n\n\n"
            "class Gateway(Base):\n    amount: int\n",
            id="pydantic-through-a-project-class",
        ),
    ],
)
def test_an_exception_or_a_value_type_is_not_counted(definitions: str) -> None:
    sources = with_checkout(definitions, "    return Gateway(amount)")

    assert hidden_dependencies_by_function(sources) == {}


def test_distinct_dependencies_are_counted_once_each() -> None:
    sources = {
        "gateway.py": GATEWAY,
        "checkout.py": (
            "import gateway\nimport subprocess\n\n\n"
            "def pay(amount):\n    first = gateway.Gateway()\n    second = gateway.Gateway()\n"
            "    subprocess.run(['sync'])\n    return first, second\n"
        ),
    }

    assert hidden_dependencies_by_function(sources) == {"pay": 2}


def test_a_class_of_the_same_module_is_not_counted() -> None:
    sources = {
        "checkout.py": GATEWAY + "\n\ndef pay(amount):\n    return Gateway().charge(amount)\n"
    }

    assert hidden_dependencies_by_function(sources) == {}


def test_a_class_of_a_test_module_is_not_counted() -> None:
    sources = {
        "tests/fakes.py": GATEWAY,
        "tests/test_checkout.py": (
            "from tests.fakes import Gateway\n\n\ndef test_pay():\n    assert Gateway()\n"
        ),
    }

    assert hidden_dependencies_by_function(sources) == {}


def test_a_class_re_exported_by_a_package_and_imported_relatively_is_resolved() -> None:
    sources = {
        "shop/__init__.py": "",
        "shop/payments/__init__.py": "from .gateway import Gateway\n",
        "shop/payments/gateway.py": GATEWAY,
        "shop/checkout.py": (
            "from .payments import Gateway\n\n\n"
            "def pay(amount):\n    return Gateway().charge(amount)\n"
        ),
    }

    assert hidden_dependencies_by_function(sources) == {"pay": 1}


def constructor_flags(sources: dict[str, str]) -> dict[str | None, bool]:
    return {measure.function: measure.is_constructor_or_factory for measure in measure(sources)}


def test_init_and_factories_are_reported_and_marked() -> None:
    sources = {
        "gateway.py": GATEWAY,
        "checkout.py": (
            "from gateway import Gateway\n\n\n"
            "class Checkout:\n"
            "    def __init__(self):\n        self.gateway = Gateway()\n\n"
            "    @classmethod\n    def from_settings(cls):\n        return cls(Gateway())\n\n"
            "    def from_cache(self):\n        return Gateway()\n\n\n"
            "def make_checkout():\n    return Gateway()\n\n\n"
            "def gateway_factory():\n    return Gateway()\n\n\n"
            "def pay():\n    return Gateway()\n"
        ),
    }

    assert constructor_flags(sources) == {
        "Checkout.__init__": True,
        "Checkout.from_settings": True,
        "Checkout.from_cache": False,
        "make_checkout": True,
        "gateway_factory": True,
        "pay": False,
    }
