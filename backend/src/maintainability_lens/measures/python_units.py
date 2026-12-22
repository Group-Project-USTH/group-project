import ast
from collections.abc import Iterator
from dataclasses import dataclass, field

FunctionNode = ast.FunctionDef | ast.AsyncFunctionDef
OVERLOAD_DECORATOR = "overload"


@dataclass(frozen=True)
class PythonUnit:
    qualified_name: str
    first_line_with_decorators: int
    line_start: int
    line_end: int
    parameter_count: int
    node: FunctionNode = field(compare=False, repr=False)
    enclosing_functions: tuple[FunctionNode, ...] = field(compare=False, repr=False)


def find_units(tree: ast.Module) -> list[PythonUnit]:
    return list(walk_units(tree.body, prefix="", is_class_body=False, enclosing_functions=()))


def walk_units(
    statements: list[ast.stmt],
    prefix: str,
    is_class_body: bool,
    enclosing_functions: tuple[FunctionNode, ...],
) -> Iterator[PythonUnit]:
    for statement in statements:
        if isinstance(statement, FunctionNode):
            if is_overload_stub(statement):
                continue
            qualified_name = prefix + statement.name
            yield to_unit(statement, qualified_name, is_class_body, enclosing_functions)
            yield from walk_units(
                statement.body,
                prefix=f"{qualified_name}.",
                is_class_body=False,
                enclosing_functions=(*enclosing_functions, statement),
            )
        elif isinstance(statement, ast.ClassDef):
            yield from walk_units(
                statement.body,
                prefix=f"{prefix}{statement.name}.",
                is_class_body=True,
                enclosing_functions=enclosing_functions,
            )
        else:
            yield from walk_units(
                nested_statements(statement), prefix, is_class_body, enclosing_functions
            )


def nested_statements(statement: ast.stmt) -> list[ast.stmt]:
    return [
        child
        for field in ("body", "orelse", "finalbody", "handlers", "cases")
        for node in getattr(statement, field, [])
        for child in ([node] if isinstance(node, ast.stmt) else node.body)
    ]


def has_decorator(node: FunctionNode, decorator_name: str) -> bool:
    return any(
        isinstance(decorator, ast.Name) and decorator.id == decorator_name
        for decorator in node.decorator_list
    )


# Why: typing.overload is never called with arguments, unlike decorators of the same name that
# register real code, such as numba's.
def is_overload_stub(node: FunctionNode) -> bool:
    return any(
        (isinstance(decorator, ast.Name) and decorator.id == OVERLOAD_DECORATOR)
        or (isinstance(decorator, ast.Attribute) and decorator.attr == OVERLOAD_DECORATOR)
        for decorator in node.decorator_list
    )


def is_static_method(node: FunctionNode) -> bool:
    return has_decorator(node, "staticmethod")


def is_class_method(node: FunctionNode) -> bool:
    return has_decorator(node, "classmethod")


def count_parameters(node: FunctionNode, is_method: bool) -> int:
    arguments = node.args
    positional_count = len(arguments.posonlyargs) + len(arguments.args)
    if is_method and not is_static_method(node) and positional_count:
        positional_count -= 1
    star_count = (arguments.vararg is not None) + (arguments.kwarg is not None)
    return positional_count + len(arguments.kwonlyargs) + star_count


def to_unit(
    node: FunctionNode,
    qualified_name: str,
    is_method: bool,
    enclosing_functions: tuple[FunctionNode, ...],
) -> PythonUnit:
    decorator_lines = [decorator.lineno for decorator in node.decorator_list]
    return PythonUnit(
        qualified_name=qualified_name,
        first_line_with_decorators=min([node.lineno, *decorator_lines]),
        line_start=node.lineno,
        line_end=node.end_lineno or node.lineno,
        parameter_count=count_parameters(node, is_method),
        node=node,
        enclosing_functions=enclosing_functions,
    )
