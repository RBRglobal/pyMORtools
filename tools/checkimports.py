"""The static modules import nothing else from the package.

A static module may import ``pymortools.errors``, so that it raises named errors, and
nothing else of the package; it imports by absolute name. ``pymortools.errors`` in turn imports
nothing from the package but its own modules, so a static module still needs no ``MOR``, no data
model and no reader.
"""

import ast

from tools.source import ERRORS_PACKAGE, PACKAGE_NAME, Finding, Module, Package

CHECK = "imports"


def _ispackage(name: str) -> bool:
    return name == PACKAGE_NAME or name.startswith(PACKAGE_NAME + ".")


def _iserrors(name: str) -> bool:
    return name == ERRORS_PACKAGE or name.startswith(ERRORS_PACKAGE + ".")


def _importednames(node: ast.Import | ast.ImportFrom) -> list[str]:
    """The dotted names of the package's modules or objects that an import reaches."""
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    base = node.module or ""
    if base == PACKAGE_NAME:
        return [f"{base}.{alias.name}" for alias in node.names]
    return [base]


def check(module: Module, package: Package) -> list[Finding]:
    """Report every import of the package from a static module or from ``errors``.

    Args:
        module: The module to check.
        package: The package it belongs to.

    Returns:
        The findings.
    """
    if not (module.isstatic or module.isunder(ERRORS_PACKAGE)):
        return []
    allowed = "pymortools.errors" if module.isstatic else "its own modules"
    findings = []
    for node in ast.walk(module.tree):
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        if isinstance(node, ast.ImportFrom) and node.level > 0:
            findings.append(
                module.finding(
                    CHECK,
                    node,
                    "A relative import. Import by absolute name; "
                    f"this module may import {allowed} and nothing else from pyMORtools.",
                )
            )
            continue
        for name in _importednames(node):
            if _ispackage(name) and not _iserrors(name):
                findings.append(
                    module.finding(
                        CHECK,
                        node,
                        f"Imports {name!r}. This module may import {allowed} and nothing else "
                        "from pyMORtools.",
                    )
                )
    return findings
