import ast

from maintainability_lens.measures.import_bindings import find_import_bindings
from maintainability_lens.measures.module_coupling import ModuleName, ProjectModules
from maintainability_lens.measures.parsed_file import ParsedFile
from maintainability_lens.measures.production_test_split import is_test_file
from maintainability_lens.measures.python_units import PythonUnit, is_class_method
from maintainability_lens.measures.unit_scope import UnitScope, find_bound_names, walk_scope
from maintainability_lens.schemas import Measure, MeasureName

# Why: the catalogue is Feathers, Working Effectively with Legacy Code (2004), ch. 9,
# "I Can't Get This Class into a Test Harness", "The Case of the Hidden Dependency".
BUILTINS_MODULE = "builtins"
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
        (BUILTINS_MODULE, "open"),
    }
)
CONSTRUCTOR_NAME = "__init__"
FACTORY_PREFIXES = ("create_", "make_", "build_")
FACTORY_SUFFIX = "_factory"
ALTERNATIVE_CONSTRUCTOR_PREFIX = "from_"

Collaborator = tuple[str, ...]


class ProjectClasses:
    def __init__(self, parsed_files: list[ParsedFile], target_name: str) -> None:
        self.project_modules = ProjectModules(
            [parsed_file.relative_file for parsed_file in parsed_files], target_name
        )
        self.class_names_by_file: dict[str, set[str]] = {}
        self.import_bindings_by_file: dict[str, dict[str, ModuleName]] = {}
        self.module_names_by_file: dict[str, set[str]] = {}
        for parsed_file in parsed_files:
            module_nodes = list(walk_scope(parsed_file.tree.body))
            file = parsed_file.relative_file
            self.class_names_by_file[file] = {
                node.name for node in module_nodes if isinstance(node, ast.ClassDef)
            }
            self.import_bindings_by_file[file] = find_import_bindings(
                module_nodes, file, self.project_modules
            )
            self.module_names_by_file[file] = find_bound_names(module_nodes)

    def find_class(
        self, path: ModuleName, importer: str, visited: frozenset[Collaborator] = frozenset()
    ) -> Collaborator | None:
        for split in range(len(path) - 1, 0, -1):
            file = self.project_modules.resolve(path[:split], importer)
            if file is None:
                continue
            if len(path) - split != 1 or (file, path[-1]) in visited:
                return None
            if path[-1] in self.class_names_by_file[file]:
                return (file, path[-1])
            re_exported = self.import_bindings_by_file[file].get(path[-1])
            if re_exported is None:
                return None
            return self.find_class(re_exported, file, visited | {(file, path[-1])})
        return None

    def resolve_name(self, name: str, unit_scope: UnitScope, file: str) -> ModuleName | None:
        binding_scope = unit_scope.find_binding_scope(name)
        if binding_scope is not None:
            return find_import_bindings(
                binding_scope.import_statements, file, self.project_modules
            ).get(name)
        if name in self.import_bindings_by_file[file]:
            return self.import_bindings_by_file[file][name]
        return None if name in self.module_names_by_file[file] else (BUILTINS_MODULE, name)

    def resolve_callee(
        self, callee: ast.expr, unit_scope: UnitScope, file: str
    ) -> ModuleName | None:
        attributes: list[str] = []
        while isinstance(callee, ast.Attribute):
            attributes.insert(0, callee.attr)
            callee = callee.value
        if not isinstance(callee, ast.Name):
            return None
        base = self.resolve_name(callee.id, unit_scope, file)
        return None if base is None else (*base, *attributes)

    def find_collaborator(self, path: ModuleName, file: str) -> Collaborator | None:
        project_class = self.find_class(path, file)
        if project_class is not None:
            class_file = project_class[0]
            is_production_elsewhere = class_file != file and not is_test_file(class_file)
            return project_class if is_production_elsewhere else None
        return path if path in STANDARD_LIBRARY_CLIENTS else None

    def find_collaborators(self, unit_scope: UnitScope, file: str) -> set[Collaborator]:
        collaborators: set[Collaborator] = set()
        for node in unit_scope.own_nodes:
            if not isinstance(node, ast.Call):
                continue
            path = self.resolve_callee(node.func, unit_scope, file)
            collaborator = None if path is None else self.find_collaborator(path, file)
            if collaborator is not None:
                collaborators.add(collaborator)
        return collaborators


def is_constructor_or_factory(unit: PythonUnit) -> bool:
    name = unit.node.name
    return (
        name == CONSTRUCTOR_NAME
        or name.startswith(FACTORY_PREFIXES)
        or name.endswith(FACTORY_SUFFIX)
        or (name.startswith(ALTERNATIVE_CONSTRUCTOR_PREFIX) and is_class_method(unit.node))
    )


def measure_constructed_collaborators(
    relative_file: str, unit_scopes: list[UnitScope], project_classes: ProjectClasses
) -> list[Measure]:
    return [
        Measure(
            name=MeasureName.CONSTRUCTED_COLLABORATORS,
            value=len(collaborators),
            function=unit_scope.unit.qualified_name,
            file=relative_file,
            line_start=unit_scope.unit.line_start,
            line_end=unit_scope.unit.line_end,
            is_constructor_or_factory=is_constructor_or_factory(unit_scope.unit),
        )
        for unit_scope in unit_scopes
        if (collaborators := project_classes.find_collaborators(unit_scope, relative_file))
    ]
