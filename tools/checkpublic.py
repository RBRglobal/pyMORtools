"""A name is public only if its module lists it in ``__all__``.

Every other function, class and variable at the top of a module starts with an underscore.
Imports are not counted. A module directly in the package is private too, except the public
``errors`` package, whose modules each define one public class.
"""

import ast

from tools.source import PACKAGE_NAME, Finding, Module, Package, dunder, publicnames

CHECK = "public"
PUBLIC_MODULES = {f"{PACKAGE_NAME}.errors"}


def _bindings(module: Module) -> list[tuple[str, ast.AST]]:
    """The names a module binds at its top level, other than by import."""
    bindings: list[tuple[str, ast.AST]] = []
    for node in module.tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bindings.append((node.name, node))
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                for child in ast.walk(target):
                    if isinstance(child, ast.Name):
                        bindings.append((child.id, child))
    return bindings


def check(module: Module, package: Package) -> list[Finding]:
    """Report every public name that the module does not list in ``__all__``.

    Args:
        module: The module to check.
        package: The package it belongs to.

    Returns:
        The findings.
    """
    findings = []
    parts = module.name.split(".")
    if len(parts) == 2 and not parts[1].startswith("_") and module.name not in PUBLIC_MODULES:
        findings.append(
            module.finding(
                CHECK,
                None,
                f"Module {module.name!r} is public. Start its name with an underscore.",
            )
        )
    listed = publicnames(module)
    for name, node in _bindings(module):
        if name.startswith("_") or dunder(name) or name in listed:
            continue
        if module.iserrorfile and isinstance(node, ast.ClassDef):
            continue
        findings.append(
            module.finding(
                CHECK,
                node,
                f"{name!r} is public but not in __all__. Add it to __all__ if users call it; "
                "otherwise start its name with an underscore.",
            )
        )
    return findings
