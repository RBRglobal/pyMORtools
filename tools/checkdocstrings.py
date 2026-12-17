"""Docstrings follow one layout.

A Google-style docstring: a summary line, a description, then the sections ``Args``,
``Returns``, ``Raises`` and ``Example``, each at most once and in that order. The class of an
error or warning in ``errors/`` has the sections ``When`` and ``What to do`` instead, both
required, as the manual's page of errors is made from them.

A function listed in ``__all__``, and the class of each ``errors/`` module, must have a
docstring.
"""

import ast

from tools.source import Finding, Module, Package, publicnames

CHECK = "docstrings"
LAYOUT = ["Args", "Returns", "Raises", "Example"]
ERROR_LAYOUT = ["When", "What to do"]
# Section headings of Google style and of numpydoc that are not part of either layout.
OTHER_SECTIONS = {
    "Arguments",
    "Attributes",
    "Examples",
    "Keyword Args",
    "Keyword Arguments",
    "Methods",
    "Note",
    "Notes",
    "Other Parameters",
    "Parameters",
    "References",
    "Return",
    "See Also",
    "Todo",
    "Warning",
    "Warnings",
    "Warns",
    "Yield",
    "Yields",
}


def _sections(docstring: str) -> list[str]:
    """The section headings of a docstring, in order: unindented lines such as ``Args:``."""
    known = set(LAYOUT) | set(ERROR_LAYOUT) | OTHER_SECTIONS
    return [
        line[:-1]
        for line in docstring.splitlines()
        if line.endswith(":") and line == line.lstrip() and line[:-1] in known
    ]


def _checkdocstring(
    module: Module, node: ast.AST, name: str, docstring: str, layout: list[str]
) -> list[Finding]:
    findings = []
    firstLine = docstring.splitlines()[0] if docstring.strip() else ""
    if not firstLine.strip() or firstLine.rstrip(":") in set(LAYOUT) | set(ERROR_LAYOUT):
        findings.append(
            module.finding(
                CHECK, node, f"The docstring of {name!r} does not start with a summary line."
            )
        )
    sections = _sections(docstring)
    for section in sections:
        if section not in layout:
            findings.append(
                module.finding(
                    CHECK,
                    node,
                    f"The docstring of {name!r} has a section {section!r}. "
                    f"Use only {', '.join(layout)}, in that order.",
                )
            )
    inLayout = [section for section in sections if section in layout]
    if inLayout != sorted(set(inLayout), key=layout.index):
        findings.append(
            module.finding(
                CHECK,
                node,
                f"The docstring of {name!r} has the sections {', '.join(inLayout)}. "
                f"Give each at most once, in the order {', '.join(layout)}.",
            )
        )
    if layout is ERROR_LAYOUT and inLayout != ERROR_LAYOUT:
        findings.append(
            module.finding(
                CHECK,
                node,
                f"The docstring of {name!r} must have the sections When and What to do.",
            )
        )
    return findings


def check(module: Module, package: Package) -> list[Finding]:
    """Report every docstring out of layout, and every required docstring that is missing.

    Args:
        module: The module to check.
        package: The package it belongs to.

    Returns:
        The findings.
    """
    findings = []
    listed = publicnames(module)
    for node in ast.walk(module.tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        isErrorClass = (
            module.iserrorfile and isinstance(node, ast.ClassDef) and node in module.tree.body
        )
        docstring = ast.get_docstring(node)
        if docstring is None:
            required = isErrorClass or (node in module.tree.body and node.name in listed)
            if required:
                findings.append(
                    module.finding(CHECK, node, f"{node.name!r} is public and has no docstring.")
                )
            continue
        layout = ERROR_LAYOUT if isErrorClass else LAYOUT
        findings += _checkdocstring(module, node, node.name, docstring, layout)
    return findings
