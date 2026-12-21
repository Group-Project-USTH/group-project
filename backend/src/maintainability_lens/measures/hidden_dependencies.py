import ast

from maintainability_lens.measures.import_bindings import find_import_bindings
from maintainability_lens.measures.module_coupling import ModuleName
from maintainability_lens.measures.project_definitions import (
    ProjectDefinition,
    ProjectDefinitions,
    Reference,
    split_dotted,
)
from maintainability_lens.measures.python_units import PythonUnit, is_class_method
from maintainability_lens.measures.unit_scope import FunctionScope, UnitScope
from maintainability_lens.schemas import Measure, MeasureName

# Why: the catalogue is Feathers, Working Effectively with Legacy Code (2004), ch. 9,
# "I Can't Get This Class into a Test Harness", "The Case of the Hidden Dependency", for
# instantiated classes and clients, and Fowler, Refactoring, 2nd ed. (2018), ch. 3,
# "Global Data", for the ambient reads.
STANDARD_LIBRARY_CLIENTS = frozenset(
    {
        ("socket", "socket"),
        ("socket", "create_connection"),
        ("http", "client", "HTTPConnection"),
        ("http", "client", "HTTPSConnection"),
        ("urllib", "request", "urlopen"),
        ("smtplib", "SMTP"),
        ("ftplib", "FTP"),
        ("sqlite3", "connect"),
        ("subprocess", "Popen"),
        ("subprocess", "run"),
        ("subprocess", "call"),
        ("subprocess", "check_output"),
    }
)
CLOCK_READS = frozenset(
    {
        ("datetime", "datetime", "now"),
        ("datetime", "datetime", "utcnow"),
        ("datetime", "datetime", "today"),
        ("datetime", "date", "today"),
        ("time", "time"),
        ("time", "time_ns"),
    }
)
ENVIRONMENT = ("os", "environ")
ENVIRONMENT_READS = frozenset({("os", "getenv")})
CONSTRUCTOR_NAME = "__init__"
FACTORY_PREFIXES = ("create_", "make_", "build_")
FACTORY_SUFFIX = "_factory"
ALTERNATIVE_CONSTRUCTOR_PREFIX = "from_"

HiddenDependency = tuple[str, ...]
THE_CLOCK: HiddenDependency = ("the clock",)
THE_ENVIRONMENT: HiddenDependency = ("the environment",)
INSTANTIATED_CLASS = "class"
MODULE_OBJECT = "object"


class UnitReferences:
    def __init__(
        self, unit_scope: UnitScope, file: str, project_definitions: ProjectDefinitions
    ) -> None:
        self.unit_scope = unit_scope
        self.file = file
        self.project_definitions = project_definitions
        self.import_bindings_by_scope: dict[int, dict[str, ModuleName]] = {}

    def import_bindings_of(self, function_scope: FunctionScope) -> dict[str, ModuleName]:
        key = id(function_scope.function)
        if key not in self.import_bindings_by_scope:
            self.import_bindings_by_scope[key] = find_import_bindings(
                function_scope.import_statements,
                self.file,
                self.project_definitions.project_modules,
            )
        return self.import_bindings_by_scope[key]

    def resolve(self, expression: ast.expr) -> Reference | None:
        dotted = split_dotted(expression)
        if dotted is None:
            return None
        name, attributes = dotted
        binding_scope = self.unit_scope.find_binding_scope(name)
        if binding_scope is None:
            return self.project_definitions.resolve_module_name(name, attributes, self.file)
        binding = self.import_bindings_of(binding_scope).get(name)
        if binding is None:
            return None
        return self.project_definitions.resolve_path((*binding, *attributes), self.file)


def find_raised_node_ids(unit_scope: UnitScope) -> set[int]:
    return {
        id(raised)
        for node in unit_scope.own_nodes
        if isinstance(node, ast.Raise)
        for raised in ast.walk(node)
    }


def find_called_dependency(
    reference: Reference | None, file: str, project_definitions: ProjectDefinitions
) -> HiddenDependency | None:
    if isinstance(reference, ProjectDefinition):
        is_collaborator_class = (
            project_definitions.is_production_class_elsewhere(reference, file)
            and not project_definitions.is_exception(reference)
            and not project_definitions.is_value_type(reference)
        )
        return (
            (INSTANTIATED_CLASS, reference.file, reference.name) if is_collaborator_class else None
        )
    if reference in STANDARD_LIBRARY_CLIENTS:
        return reference
    return THE_CLOCK if reference in CLOCK_READS else None


def find_read_dependency(
    reference: Reference | None, file: str, project_definitions: ProjectDefinitions
) -> HiddenDependency | None:
    if isinstance(reference, ProjectDefinition):
        is_module_object = project_definitions.is_production_instance_elsewhere(reference, file)
        return (MODULE_OBJECT, reference.file, reference.name) if is_module_object else None
    if reference is not None and (reference[:2] == ENVIRONMENT or reference in ENVIRONMENT_READS):
        return THE_ENVIRONMENT
    return None


def find_hidden_dependencies(
    unit_scope: UnitScope, file: str, project_definitions: ProjectDefinitions
) -> set[HiddenDependency]:
    unit_references = UnitReferences(unit_scope, file, project_definitions)
    raised_node_ids = find_raised_node_ids(unit_scope)
    dependencies: set[HiddenDependency | None] = set()
    for node in unit_scope.own_nodes:
        if isinstance(node, ast.Call):
            reference = unit_references.resolve(node.func)
            is_raised_class = isinstance(reference, ProjectDefinition) and (
                id(node) in raised_node_ids
            )
            if not is_raised_class:
                dependencies.add(find_called_dependency(reference, file, project_definitions))
        if isinstance(node, ast.Name | ast.Attribute):
            reference = unit_references.resolve(node)
            dependencies.add(find_read_dependency(reference, file, project_definitions))
    return {dependency for dependency in dependencies if dependency is not None}


def is_constructor_or_factory(unit: PythonUnit) -> bool:
    name = unit.node.name
    return (
        name == CONSTRUCTOR_NAME
        or name.startswith(FACTORY_PREFIXES)
        or name.endswith(FACTORY_SUFFIX)
        or (name.startswith(ALTERNATIVE_CONSTRUCTOR_PREFIX) and is_class_method(unit.node))
    )


def measure_hidden_dependencies(
    relative_file: str, unit_scopes: list[UnitScope], project_definitions: ProjectDefinitions
) -> list[Measure]:
    return [
        Measure(
            name=MeasureName.HIDDEN_DEPENDENCIES,
            value=len(dependencies),
            function=unit_scope.unit.qualified_name,
            file=relative_file,
            line_start=unit_scope.unit.line_start,
            line_end=unit_scope.unit.line_end,
            is_constructor_or_factory=is_constructor_or_factory(unit_scope.unit),
        )
        for unit_scope in unit_scopes
        if (
            dependencies := find_hidden_dependencies(unit_scope, relative_file, project_definitions)
        )
    ]
