import ast
from collections.abc import Iterable

from maintainability_lens.measures.module_coupling import ModuleName, ProjectModules

WILDCARD = "*"


def find_import_bindings(
    nodes: Iterable[ast.AST], importer: str, project_modules: ProjectModules
) -> dict[str, ModuleName]:
    bindings: dict[str, ModuleName] = {}
    for node in nodes:
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname is None:
                    top_level = alias.name.split(".")[0]
                    bindings[top_level] = (top_level,)
                else:
                    bindings[alias.asname] = tuple(alias.name.split("."))
        elif isinstance(node, ast.ImportFrom):
            base = project_modules.relative_base(importer, node.level) if node.level else ()
            if base is None:
                continue
            module_name = base + tuple(node.module.split(".") if node.module else ())
            for alias in node.names:
                if alias.name != WILDCARD:
                    bindings[alias.asname or alias.name] = (*module_name, alias.name)
    return bindings
