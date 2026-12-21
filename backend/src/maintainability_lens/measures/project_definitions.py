import ast
import builtins
from dataclasses import dataclass

from maintainability_lens.measures.import_bindings import find_import_bindings
from maintainability_lens.measures.module_coupling import ModuleName, ProjectModules
from maintainability_lens.measures.parsed_file import ParsedFile
from maintainability_lens.measures.production_test_split import is_test_file
from maintainability_lens.measures.unit_scope import find_bound_names, walk_scope

BUILTINS_MODULE = "builtins"
DATACLASS_DECORATOR = "dataclass"
ENUM_BASES = frozenset({"Enum", "IntEnum", "StrEnum", "Flag", "IntFlag", "ReprEnum"})
VALUE_TYPE_BASES = frozenset({"NamedTuple", "TypedDict", "BaseModel", *ENUM_BASES})
# Why: these calls return a class or a constant, not an instance a unit depends on.
NOT_INSTANCE_FACTORIES = frozenset(
    {
        "namedtuple",
        "NamedTuple",
        "NewType",
        "TypeVar",
        "ParamSpec",
        "TypeVarTuple",
        "TypedDict",
        "TypeAliasType",
        "make_dataclass",
        "frozenset",
        "tuple",
        "object",
        "compile",
        *ENUM_BASES,
    }
)


@dataclass(frozen=True)
class ProjectDefinition:
    file: str
    name: str


Reference = ProjectDefinition | ModuleName


def find_terminal_name(expression: ast.expr) -> str | None:
    match expression:
        case ast.Call(func=function):
            return find_terminal_name(function)
        case ast.Attribute(attr=name) | ast.Name(id=name):
            return name
    return None


def split_dotted(expression: ast.expr) -> tuple[str, ModuleName] | None:
    attributes: list[str] = []
    while isinstance(expression, ast.Attribute):
        attributes.insert(0, expression.attr)
        expression = expression.value
    return (expression.id, tuple(attributes)) if isinstance(expression, ast.Name) else None


def is_builtin_exception(path: ModuleName) -> bool:
    if len(path) != 2 or path[0] != BUILTINS_MODULE:
        return False
    builtin = getattr(builtins, path[1], None)
    return isinstance(builtin, type) and issubclass(builtin, BaseException)


def is_dataclass(class_node: ast.ClassDef) -> bool:
    return any(
        find_terminal_name(decorator) == DATACLASS_DECORATOR
        for decorator in class_node.decorator_list
    )


def find_instance_names(module_nodes: list[ast.AST]) -> set[str]:
    instance_names: set[str] = set()
    for node in module_nodes:
        match node:
            case ast.Assign(targets=targets, value=ast.Call(func=function)) if (
                find_terminal_name(function) not in NOT_INSTANCE_FACTORIES
            ):
                instance_names.update(
                    target.id for target in targets if isinstance(target, ast.Name)
                )
            case ast.AnnAssign(target=ast.Name(id=name), value=ast.Call(func=function)) if (
                find_terminal_name(function) not in NOT_INSTANCE_FACTORIES
            ):
                instance_names.add(name)
    definitions = {
        node.name
        for node in module_nodes
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef)
    }
    return instance_names - definitions


class ProjectDefinitions:
    def __init__(self, parsed_files: list[ParsedFile], target_name: str) -> None:
        self.project_modules = ProjectModules(
            [parsed_file.relative_file for parsed_file in parsed_files], target_name
        )
        self.classes_by_file: dict[str, dict[str, ast.ClassDef]] = {}
        self.instance_names_by_file: dict[str, set[str]] = {}
        self.import_bindings_by_file: dict[str, dict[str, ModuleName]] = {}
        self.module_names_by_file: dict[str, set[str]] = {}
        self.is_exception_cache: dict[ProjectDefinition, bool] = {}
        self.is_value_type_cache: dict[ProjectDefinition, bool] = {}
        for parsed_file in parsed_files:
            module_nodes = list(walk_scope(parsed_file.tree.body))
            file = parsed_file.relative_file
            self.classes_by_file[file] = {
                node.name: node for node in module_nodes if isinstance(node, ast.ClassDef)
            }
            self.instance_names_by_file[file] = find_instance_names(module_nodes)
            self.import_bindings_by_file[file] = find_import_bindings(
                module_nodes, file, self.project_modules
            )
            self.module_names_by_file[file] = find_bound_names(module_nodes)

    def find_definition(
        self, path: ModuleName, importer: str, visited: frozenset[ProjectDefinition] = frozenset()
    ) -> ProjectDefinition | None:
        for split in range(len(path) - 1, 0, -1):
            file = self.project_modules.resolve(path[:split], importer)
            if file is None:
                continue
            definition = ProjectDefinition(file, path[-1])
            if len(path) - split != 1 or definition in visited:
                return None
            re_exported = self.import_bindings_by_file[file].get(definition.name)
            if re_exported is None:
                return definition
            return self.find_definition(re_exported, file, visited | {definition})
        return None

    def resolve_path(self, path: ModuleName, file: str) -> Reference:
        return self.find_definition(path, file) or path

    def resolve_module_name(self, name: str, attributes: ModuleName, file: str) -> Reference | None:
        if name in self.import_bindings_by_file[file]:
            return self.resolve_path((*self.import_bindings_by_file[file][name], *attributes), file)
        if name in self.classes_by_file[file] and not attributes:
            return ProjectDefinition(file, name)
        if name in self.module_names_by_file[file]:
            return None
        return (BUILTINS_MODULE, name, *attributes)

    def resolve_module_level(self, expression: ast.expr, file: str) -> Reference | None:
        dotted = split_dotted(expression)
        return None if dotted is None else self.resolve_module_name(*dotted, file)

    def class_of(self, definition: ProjectDefinition) -> ast.ClassDef | None:
        return self.classes_by_file[definition.file].get(definition.name)

    def is_production_class_elsewhere(self, definition: ProjectDefinition, file: str) -> bool:
        return (
            self.class_of(definition) is not None
            and definition.file != file
            and not is_test_file(definition.file)
        )

    def is_production_instance_elsewhere(self, definition: ProjectDefinition, file: str) -> bool:
        return (
            definition.name in self.instance_names_by_file[definition.file]
            and definition.file != file
            and not is_test_file(definition.file)
        )

    def resolve_bases(
        self, definition: ProjectDefinition
    ) -> list[tuple[ast.expr, Reference | None]]:
        class_node = self.class_of(definition)
        bases = [] if class_node is None else class_node.bases
        return [(base, self.resolve_module_level(base, definition.file)) for base in bases]

    def is_exception(self, definition: ProjectDefinition) -> bool:
        if definition not in self.is_exception_cache:
            self.is_exception_cache[definition] = False
            self.is_exception_cache[definition] = any(
                self.is_exception(reference)
                if isinstance(reference, ProjectDefinition)
                else reference is not None and is_builtin_exception(reference)
                for _, reference in self.resolve_bases(definition)
            )
        return self.is_exception_cache[definition]

    def is_value_type(self, definition: ProjectDefinition) -> bool:
        if definition not in self.is_value_type_cache:
            self.is_value_type_cache[definition] = False
            class_node = self.class_of(definition)
            self.is_value_type_cache[definition] = (
                class_node is not None and is_dataclass(class_node)
            ) or any(
                find_terminal_name(base) in VALUE_TYPE_BASES
                or (isinstance(reference, ProjectDefinition) and self.is_value_type(reference))
                for base, reference in self.resolve_bases(definition)
            )
        return self.is_value_type_cache[definition]
