import ast
from collections.abc import Iterable, Iterator

from maintainability_lens.measures.parsed_file import ParsedFile
from maintainability_lens.measures.unit_scope import UnitScope, walk_scope
from maintainability_lens.schemas import Measure, MeasureName

# Why: the catalogue is Fowler, Refactoring, 2nd ed. (2018), ch. 3, "Global Data" and
# "Mutable Data". A module-level collection that no unit mutates is a constant lookup table.
COLLECTIONS_MODULE = "collections"
COLLECTIONS_CONSTRUCTORS = frozenset({"defaultdict", "OrderedDict", "deque", "Counter"})
MUTABLE_CONSTRUCTORS = frozenset({"list", "dict", "set", "bytearray", *COLLECTIONS_CONSTRUCTORS})
MUTATING_METHODS = frozenset(
    {
        "append",
        "extend",
        "insert",
        "add",
        "update",
        "pop",
        "popitem",
        "remove",
        "discard",
        "clear",
        "setdefault",
        "appendleft",
        "extendleft",
    }
)


def is_mutable_value(value: ast.expr | None) -> bool:
    match value:
        case ast.List() | ast.Dict() | ast.Set() | ast.ListComp() | ast.DictComp() | ast.SetComp():
            return True
        case ast.Call(func=ast.Name(id=constructor)):
            return constructor in MUTABLE_CONSTRUCTORS
        case ast.Call(func=ast.Attribute(value=ast.Name(id=module), attr=constructor)):
            return module == COLLECTIONS_MODULE and constructor in COLLECTIONS_CONSTRUCTORS
    return False


def find_mutable_module_names(tree: ast.Module) -> set[str]:
    names: set[str] = set()
    for node in walk_scope(tree.body):
        match node:
            case ast.Assign(targets=targets, value=value) if is_mutable_value(value):
                names.update(target.id for target in targets if isinstance(target, ast.Name))
            case ast.AnnAssign(target=ast.Name(id=name), value=value) if is_mutable_value(value):
                names.add(name)
    return names


def find_root_name(expression: ast.expr) -> str | None:
    while isinstance(expression, ast.Subscript):
        expression = expression.value
    return expression.id if isinstance(expression, ast.Name) else None


def find_written_names(node: ast.AST, global_names: frozenset[str]) -> Iterator[str | None]:
    match node:
        case ast.Call(func=ast.Attribute(value=receiver, attr=method)) if (
            method in MUTATING_METHODS
        ):
            yield find_root_name(receiver)
        case ast.Subscript(ctx=ast.Store() | ast.Del()):
            yield find_root_name(node)
        case ast.Name(id=name, ctx=ast.Store() | ast.Del()) if name in global_names:
            yield name


def find_module_aliases(unit_scope: UnitScope) -> dict[str, str]:
    return {
        target.id: value
        for node in unit_scope.own_nodes
        if isinstance(node, ast.Assign)
        and isinstance(node.value, ast.Name)
        and unit_scope.is_module_name(value := node.value.id)
        for target in node.targets
        if isinstance(target, ast.Name) and not unit_scope.is_module_name(target.id)
    }


def find_mutated_module_names(unit_scope: UnitScope) -> set[str]:
    aliases = find_module_aliases(unit_scope)
    written_names = {
        name
        for node in unit_scope.own_nodes
        for name in find_written_names(node, unit_scope.global_names)
        if name is not None
    }
    return {
        name if unit_scope.is_module_name(name) else aliases[name]
        for name in written_names
        if unit_scope.is_module_name(name) or name in aliases
    }


def find_used_module_names(unit_scope: UnitScope) -> set[str]:
    return {
        node.id
        for node in unit_scope.own_nodes
        if isinstance(node, ast.Name) and unit_scope.is_module_name(node.id)
    }


def find_module_state(tree: ast.Module, unit_scopes: Iterable[UnitScope]) -> set[str]:
    declared_global = {name for unit_scope in unit_scopes for name in unit_scope.global_names}
    mutated = {name for unit_scope in unit_scopes for name in find_mutated_module_names(unit_scope)}
    return (find_mutable_module_names(tree) | declared_global) & mutated


def measure_module_state(parsed_file: ParsedFile, unit_scopes: list[UnitScope]) -> list[Measure]:
    module_state = find_module_state(parsed_file.tree, unit_scopes)
    return [
        Measure(
            name=MeasureName.MODULE_STATE,
            value=len(used_state),
            function=unit_scope.unit.qualified_name,
            file=parsed_file.relative_file,
            line_start=unit_scope.unit.line_start,
            line_end=unit_scope.unit.line_end,
        )
        for unit_scope in unit_scopes
        if (used_state := find_used_module_names(unit_scope) & module_state)
    ]
