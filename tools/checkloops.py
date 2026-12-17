"""No static method loops over samples in Python.

In a static module every Python loop is refused: ``for``, ``while``, comprehensions, and the
functions that hide one (``numpy.vectorize``, ``numpy.apply_along_axis``, ``numpy.frompyfunc``,
``map``, ``filter``). A loop that does not visit samples one at a time, such as a loop over casts
or channels, or profile detection, the one exception, is accepted when its line says why:

    for cast in casts:  # loop allowed: one pass per cast

The reviewer reads the reason. The check reads only static modules: the methods do no numerics.
"""

import ast

from tools.source import Finding, Module, Package

CHECK = "loops"
MARKER = "loop allowed:"
_LOOPS = (ast.For, ast.AsyncFor, ast.While, ast.ListComp, ast.SetComp, ast.DictComp)
_HIDDEN_LOOPS = {"vectorize", "apply_along_axis", "frompyfunc", "map", "filter"}


def _isallowed(module: Module, node: ast.AST) -> bool:
    comment = module.comment(getattr(node, "lineno", 0))
    return comment.startswith(MARKER) and bool(comment[len(MARKER) :].strip())


def _calledname(node: ast.Call) -> str:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return ""


def check(module: Module, package: Package) -> list[Finding]:
    """Report every Python loop in a static module that does not say why it is allowed.

    Args:
        module: The module to check.
        package: The package it belongs to.

    Returns:
        The findings.
    """
    if not module.isstatic:
        return []
    findings = []
    for node in ast.walk(module.tree):
        if isinstance(node, (*_LOOPS, ast.GeneratorExp)):
            what = f"A {type(node).__name__} loop"
        elif isinstance(node, ast.Call) and _calledname(node) in _HIDDEN_LOOPS:
            what = f"{_calledname(node)}(), which loops in Python,"
        else:
            continue
        if not _isallowed(module, node):
            findings.append(
                module.finding(
                    CHECK,
                    node,
                    f"{what} is in a static module. Work on whole arrays with numpy; "
                    f"if the loop does not visit samples one at a time, say why on its line: "
                    f"'# {MARKER} <reason>'.",
                )
            )
    return findings
