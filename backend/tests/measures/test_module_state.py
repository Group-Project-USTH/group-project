import pytest

from maintainability_lens.measures.module_state import measure_module_state
from maintainability_lens.measures.parsed_file import parse_source
from maintainability_lens.measures.python_units import find_units
from maintainability_lens.measures.unit_scope import find_unit_scope
from maintainability_lens.schemas import Measure, MeasureName


def measure(source: str) -> list[Measure]:
    parsed_file = parse_source(source, "app.py")
    assert parsed_file is not None
    unit_scopes = [find_unit_scope(unit) for unit in find_units(parsed_file.tree)]
    return measure_module_state(parsed_file, unit_scopes)


def module_state_by_function(source: str) -> dict[str | None, int]:
    return {measure.function: measure.value for measure in measure(source)}


REGISTRY = """
HANDLERS = []


def register(handler):
    HANDLERS.append(handler)


def dispatch(event):
    for handler in HANDLERS:
        handler(event)


def pure(value):
    return value
"""


def test_a_mutated_module_level_list_is_counted_in_every_unit_that_uses_it() -> None:
    assert module_state_by_function(REGISTRY) == {"register": 1, "dispatch": 1}


def test_the_measure_cites_the_unit_and_its_lines() -> None:
    assert measure(REGISTRY)[0] == Measure(
        name=MeasureName.MODULE_STATE,
        value=1,
        function="register",
        file="app.py",
        line_start=5,
        line_end=6,
    )


def test_a_module_level_dict_that_no_unit_mutates_is_a_lookup_table() -> None:
    source = (
        'UNITS = {"kb": 1024, "mb": 1048576}\n\n\ndef to_bytes(unit):\n    return UNITS[unit]\n'
    )

    assert module_state_by_function(source) == {}


def test_a_global_rebinding_is_counted() -> None:
    source = (
        "_session = None\n\n\n"
        "def connect():\n    global _session\n    _session = object()\n\n\n"
        "def session():\n    return _session\n"
    )

    assert module_state_by_function(source) == {"connect": 1, "session": 1}


def test_a_name_declared_global_but_never_rebound_is_not_counted() -> None:
    source = "LIMIT = 3\n\n\ndef limit():\n    global LIMIT\n    return LIMIT\n"

    assert module_state_by_function(source) == {}


@pytest.mark.parametrize(
    ("binding", "mutation"),
    [
        pytest.param("CACHE = {}", "CACHE[key] = value", id="subscript-assignment"),
        pytest.param("CACHE = dict()", "del CACHE[key]", id="subscript-deletion"),
        pytest.param("CACHE = collections.defaultdict(int)", "CACHE[key] += 1", id="augmented"),
        pytest.param("CACHE = defaultdict(list)", "CACHE[key].append(value)", id="nested"),
        pytest.param("CACHE = OrderedDict()", "CACHE.popitem()", id="ordered-dict"),
        pytest.param("CACHE = deque()", "CACHE.appendleft(value)", id="deque"),
        pytest.param("CACHE = {k: 0 for k in 'ab'}", "CACHE.setdefault(key, value)", id="comp"),
        pytest.param("CACHE: set[str] = set()", "CACHE.add(key)", id="annotated"),
        pytest.param("CACHE = bytearray()", "CACHE.extend(value)", id="bytearray"),
        pytest.param("CACHE = []", "alias = CACHE\n    alias.append(value)", id="local-alias"),
        pytest.param("CACHE = bytearray()", "buffer = CACHE\n    del buffer[:]", id="alias-del"),
    ],
)
def test_each_way_of_binding_and_mutating_a_module_level_collection_is_counted(
    binding: str, mutation: str
) -> None:
    source = f"{binding}\n\n\ndef store(key, value):\n    {mutation}\n"

    assert module_state_by_function(source) == {"store": 1}


def test_a_local_or_parameter_with_the_same_name_is_not_module_state() -> None:
    source = (
        "items = []\n\n\n"
        "def fill():\n    items.append(1)\n\n\n"
        "def local():\n    items = []\n    items.append(2)\n    return items\n\n\n"
        "def parameter(items):\n    items.append(3)\n"
    )

    assert module_state_by_function(source) == {"fill": 1}


def test_a_mutation_at_module_level_does_not_make_the_collection_state() -> None:
    source = 'ROUTES = {}\nROUTES["home"] = "/"\n\n\ndef route(name):\n    return ROUTES[name]\n'

    assert module_state_by_function(source) == {}


def test_distinct_objects_are_counted_once_each() -> None:
    source = (
        "SEEN = set()\nORDER = []\n\n\n"
        "def visit(node):\n    if node not in SEEN:\n        SEEN.add(node)\n"
        "        ORDER.append(node)\n    return SEEN, ORDER\n"
    )

    assert module_state_by_function(source) == {"visit": 2}


def test_a_method_and_a_nested_function_are_their_own_units() -> None:
    source = (
        "LOG = []\n\n\n"
        "class Recorder:\n    def record(self, line):\n        LOG.append(line)\n\n\n"
        "def outer():\n    def inner():\n        LOG.clear()\n    return inner\n"
    )

    assert module_state_by_function(source) == {"Recorder.record": 1, "outer.inner": 1}


def test_a_closure_over_an_enclosing_local_is_not_module_state() -> None:
    source = (
        "items = []\n\n\n"
        "def reset():\n    items.clear()\n\n\n"
        "def outer():\n    items = []\n\n    def inner():\n        items.append(1)\n"
        "    return inner\n"
    )

    assert module_state_by_function(source) == {"reset": 1}
