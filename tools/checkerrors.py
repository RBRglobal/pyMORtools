"""Every error and warning that pyMORtools raises itself has a name in ``errors/``.

- ``raise`` names a class defined in ``errors/``. A bare ``raise``, and raising again an
  exception caught by ``except ... as name``, are accepted.
- ``warnings.warn`` gives a category, and the category is a class defined in ``errors/``.
- Each module of ``errors/`` defines one class, named as the module (``morerror.py`` holds
  ``MORError``), that derives from another class of ``errors/``; ``MORError`` and ``MORWarning``
  are the roots.
"""

import ast

from tools.source import Finding, Module, Package

CHECK = "errors"
ROOTS = {"MORError", "MORWarning"}


def _lastname(node: ast.expr | None) -> str:
    """The name at the end of ``Name`` or ``module.Name``, called or not."""
    if isinstance(node, ast.Call):
        node = node.func
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ""


def _caughtnames(tree: ast.AST) -> set[str]:
    return {
        node.name for node in ast.walk(tree) if isinstance(node, ast.ExceptHandler) and node.name
    }


def _iswarn(node: ast.Call) -> bool:
    function = node.func
    if isinstance(function, ast.Attribute):
        return (
            function.attr == "warn"
            and isinstance(function.value, ast.Name)
            and function.value.id == "warnings"
        )
    return isinstance(function, ast.Name) and function.id == "warn"


def _category(node: ast.Call) -> ast.expr | None:
    for keyword in node.keywords:
        if keyword.arg == "category":
            return keyword.value
    return node.args[1] if len(node.args) > 1 else None


def _checkraises(module: Module, package: Package) -> list[Finding]:
    findings = []
    caught = _caughtnames(module.tree)
    for node in ast.walk(module.tree):
        if isinstance(node, ast.Raise) and node.exc is not None:
            name = _lastname(node.exc)
            reraised = isinstance(node.exc, ast.Name) and name in caught
            if name not in package.errorNames and not reraised:
                findings.append(
                    module.finding(
                        CHECK,
                        node,
                        f"Raises {name or 'an exception'!r}, which has no file in errors/. "
                        "Raise a class of pymortools.errors, or add one: README.md says how.",
                    )
                )
        elif isinstance(node, ast.Call) and _iswarn(node):
            category = _category(node)
            if category is None:
                findings.append(
                    module.finding(
                        CHECK,
                        node,
                        "A warning without a category. Give a category from pymortools.errors.",
                    )
                )
            elif _lastname(category) not in package.errorNames:
                findings.append(
                    module.finding(
                        CHECK,
                        node,
                        f"A warning of category {_lastname(category)!r}, which has no file in "
                        "errors/. Use a category from pymortools.errors, or add one.",
                    )
                )
    return findings


def _checkerrorfile(module: Module, package: Package) -> list[Finding]:
    classes = [node for node in module.tree.body if isinstance(node, ast.ClassDef)]
    if len(classes) != 1:
        return [
            module.finding(
                CHECK,
                classes[1] if len(classes) > 1 else None,
                f"An errors/ module defines {len(classes)} classes. Define exactly one.",
            )
        ]
    errorClass = classes[0]
    findings = []
    if errorClass.name.lower() != module.shortName:
        findings.append(
            module.finding(
                CHECK,
                errorClass,
                f"Class {errorClass.name!r} is in {module.shortName}.py. "
                f"Name the file {errorClass.name.lower()}.py.",
            )
        )
    bases = {_lastname(base) for base in errorClass.bases}
    if errorClass.name not in ROOTS and not bases & package.errorNames:
        findings.append(
            module.finding(
                CHECK,
                errorClass,
                f"Class {errorClass.name!r} does not derive from a class of errors/. "
                "Derive it from MORError or MORWarning, or a subclass of one.",
            )
        )
    return findings


def check(module: Module, package: Package) -> list[Finding]:
    """Report every error or warning without a name in ``errors/``, and every malformed file there.

    Args:
        module: The module to check.
        package: The package it belongs to.

    Returns:
        The findings.
    """
    findings = _checkraises(module, package)
    if module.iserrorfile:
        findings += _checkerrorfile(module, package)
    return findings
