import ast
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from maintainability_lens.measures.python_units import FunctionNode, PythonUnit

ImportStatement = ast.Import | ast.ImportFrom
NestedScope = ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef


@dataclass(frozen=True)
class FunctionScope:
    function: FunctionNode
    local_names: frozenset[str]
    global_names: frozenset[str]
    import_statements: tuple[ImportStatement, ...]


@dataclass(frozen=True)
class UnitScope:
    unit: PythonUnit
    own_nodes: tuple[ast.AST, ...]
    function_scopes: tuple[FunctionScope, ...]

    @property
    def global_names(self) -> frozenset[str]:
        return self.function_scopes[0].global_names

    def find_binding_scope(self, name: str) -> FunctionScope | None:
        for function_scope in self.function_scopes:
            if name in function_scope.global_names:
                return None
            if name in function_scope.local_names:
                return function_scope
        return None

    def is_module_name(self, name: str) -> bool:
        return self.find_binding_scope(name) is None


def evaluated_in_enclosing_scope(nested: NestedScope) -> list[ast.AST]:
    if isinstance(nested, ast.ClassDef):
        return [*nested.decorator_list, *nested.bases, *nested.keywords]
    defaults = [default for default in nested.args.kw_defaults if default is not None]
    return [*nested.decorator_list, *nested.args.defaults, *defaults]


def walk_scope(statements: Iterable[ast.AST]) -> Iterator[ast.AST]:
    pending = list(statements)
    while pending:
        node = pending.pop()
        yield node
        if isinstance(node, NestedScope):
            pending.extend(evaluated_in_enclosing_scope(node))
        else:
            pending.extend(ast.iter_child_nodes(node))


def names_bound_by(node: ast.AST) -> set[str]:
    match node:
        case ast.Name(id=name, ctx=ast.Store() | ast.Del()):
            return {name}
        case ast.FunctionDef(name=name) | ast.AsyncFunctionDef(name=name) | ast.ClassDef(name=name):
            return {name}
        case ast.Import(names=aliases) | ast.ImportFrom(names=aliases):
            return {
                alias.asname or alias.name.split(".")[0] for alias in aliases if alias.name != "*"
            }
        case ast.ExceptHandler(name=str(name)) | ast.MatchAs(name=str(name)):
            return {name}
        case ast.MatchStar(name=str(name)) | ast.MatchMapping(rest=str(name)):
            return {name}
    return set()


def find_bound_names(nodes: Iterable[ast.AST]) -> set[str]:
    return {name for node in nodes for name in names_bound_by(node)}


def find_parameter_names(function: FunctionNode) -> set[str]:
    arguments = function.args
    return {
        argument.arg
        for argument in (
            *arguments.posonlyargs,
            *arguments.args,
            *arguments.kwonlyargs,
            arguments.vararg,
            arguments.kwarg,
        )
        if argument is not None
    }


def find_function_scope(function: FunctionNode, own_nodes: tuple[ast.AST, ...]) -> FunctionScope:
    global_names = {
        name for node in own_nodes if isinstance(node, ast.Global) for name in node.names
    }
    nonlocal_names = {
        name for node in own_nodes if isinstance(node, ast.Nonlocal) for name in node.names
    }
    bound_names = find_parameter_names(function) | find_bound_names(own_nodes)
    return FunctionScope(
        function=function,
        local_names=frozenset(bound_names - global_names - nonlocal_names),
        global_names=frozenset(global_names),
        import_statements=tuple(node for node in own_nodes if isinstance(node, ImportStatement)),
    )


def find_unit_scope(unit: PythonUnit) -> UnitScope:
    own_nodes = tuple(walk_scope(unit.node.body))
    enclosing_scopes = tuple(
        find_function_scope(function, tuple(walk_scope(function.body)))
        for function in reversed(unit.enclosing_functions)
    )
    return UnitScope(
        unit=unit,
        own_nodes=own_nodes,
        function_scopes=(find_function_scope(unit.node, own_nodes), *enclosing_scopes),
    )
