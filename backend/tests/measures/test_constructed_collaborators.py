import pytest

from maintainability_lens.measures.constructed_collaborators import (
    ProjectClasses,
    measure_constructed_collaborators,
)
from maintainability_lens.measures.parsed_file import ParsedFile, parse_source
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
    project_classes = ProjectClasses(parsed_files, "shop")
    return [
        measure
        for parsed_file in parsed_files
        for measure in measure_constructed_collaborators(
            parsed_file.relative_file,
            [find_unit_scope(unit) for unit in find_units(parsed_file.tree)],
            project_classes,
        )
    ]


def collaborators_by_function(sources: dict[str, str]) -> dict[str | None, int]:
    return {measure.function: measure.value for measure in measure(sources)}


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
            name=MeasureName.CONSTRUCTED_COLLABORATORS,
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

    assert collaborators_by_function(sources) == {}


def test_open_is_counted() -> None:
    sources = {
        "report.py": (
            "def save(text):\n    with open('out.txt', 'w') as file:\n        file.write(text)\n"
        )
    }

    assert collaborators_by_function(sources) == {"save": 1}


def test_a_module_that_defines_its_own_open_does_not_call_the_builtin() -> None:
    sources = {
        "report.py": "def open(name):\n    return name\n\n\ndef save():\n    return open('x')\n"
    }

    assert collaborators_by_function(sources) == {}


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
    assert collaborators_by_function({"client.py": source}) == {"run": 1}


def test_a_standard_library_call_off_the_list_is_not_counted() -> None:
    sources = {"paths.py": "import os\n\n\ndef here():\n    return os.getcwd()\n"}

    assert collaborators_by_function(sources) == {}


def test_distinct_collaborators_are_counted_once_each() -> None:
    sources = {
        "gateway.py": GATEWAY,
        "checkout.py": (
            "import gateway\n\n\n"
            "def pay(amount):\n    first = gateway.Gateway()\n    second = gateway.Gateway()\n"
            "    open('log').close()\n    return first, second\n"
        ),
    }

    assert collaborators_by_function(sources) == {"pay": 2}


def test_a_class_of_the_same_module_is_not_counted() -> None:
    sources = {
        "checkout.py": GATEWAY + "\n\ndef pay(amount):\n    return Gateway().charge(amount)\n"
    }

    assert collaborators_by_function(sources) == {}


def test_a_class_of_a_test_module_is_not_counted() -> None:
    sources = {
        "tests/fakes.py": GATEWAY,
        "tests/test_checkout.py": (
            "from tests.fakes import Gateway\n\n\ndef test_pay():\n    assert Gateway()\n"
        ),
    }

    assert collaborators_by_function(sources) == {}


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

    assert collaborators_by_function(sources) == {"pay": 1}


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
