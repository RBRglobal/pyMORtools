"""Names follow one rule per kind of name.

- Functions: lowercase run together, acronyms capitalised (``derivesalinity``, ``deriveSA``).
  A single capital followed by a lowercase letter starts a camelCase word and is refused
  (``deriveSalinity``); a run of capitals is an acronym (``calculateCTlag``, ``MOR2CSV``).
- Arguments, local variables and attributes: lowerCamelCase (``windowLength``).
- Classes: CapWords. Constants: ``UPPER_SNAKE``. Modules: lowercase run together.
- A leading underscore marks a private name and is not part of the rule.
- A name spelled as the .mor file spells it (``group_label``) is accepted on a line that ends
  with the comment ``# mor-name``.
"""

import ast
import re

from tools.source import Finding, Module, Package, dunder

CHECK = "naming"
MOR_NAME_MARKER = "mor-name"

_FUNCTION = re.compile(r"[A-Za-z][A-Za-z0-9]*")
_CAMEL_WORD = re.compile(r"(?<![A-Z])[A-Z][a-z]")
_LOWER_CAMEL = re.compile(r"[a-z][A-Za-z0-9]*")
_CAP_WORDS = re.compile(r"[A-Z][A-Za-z0-9]*")
_UPPER_SNAKE = re.compile(r"[A-Z][A-Z0-9]*(_[A-Z0-9]+)*")
_SNAKE = re.compile(r"[a-z][a-z0-9]*(_[a-z0-9]+)*")
_MODULE = re.compile(r"[a-z][a-z0-9]*")


def _bare(name: str) -> str:
    """The name without its leading underscores."""
    return name.lstrip("_")


def _isfunctionname(name: str) -> bool:
    bare = _bare(name)
    return bool(_FUNCTION.fullmatch(bare)) and not _CAMEL_WORD.search(bare)


def _isvariablename(name: str) -> bool:
    return name == "_" or bool(_LOWER_CAMEL.fullmatch(_bare(name)))


class _Visitor(ast.NodeVisitor):
    """Walks a module, knowing whether each name is bound in a module, class or function."""

    def __init__(self, module: Module) -> None:
        self.module = module
        self.scopes = ["module"]
        self.findings: list[Finding] = []

    def report(self, node: ast.AST, kind: str, name: str, rule: str) -> None:
        if self.module.comment(getattr(node, "lineno", 0)) == MOR_NAME_MARKER and _SNAKE.fullmatch(
            _bare(name)
        ):
            return
        self.findings.append(
            self.module.finding(CHECK, node, f"{kind} {name!r} is not {rule}. Rename it.")
        )

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        if not dunder(node.name) and not _isfunctionname(node.name):
            self.report(
                node,
                "Function",
                node.name,
                "lowercase run together with acronyms capitalised (derivesalinity, deriveSA)",
            )
        arguments = node.args
        for argument in [
            *arguments.posonlyargs,
            *arguments.args,
            *arguments.kwonlyargs,
            *([arguments.vararg] if arguments.vararg else []),
            *([arguments.kwarg] if arguments.kwarg else []),
        ]:
            if not _LOWER_CAMEL.fullmatch(argument.arg):
                self.report(argument, "Argument", argument.arg, "lowerCamelCase (windowLength)")
        self.scopes.append("function")
        self.generic_visit(node)
        self.scopes.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Lambda(self, node: ast.Lambda) -> None:
        for argument in node.args.args:
            if not _LOWER_CAMEL.fullmatch(argument.arg):
                self.report(argument, "Argument", argument.arg, "lowerCamelCase (windowLength)")
        self.scopes.append("function")
        self.generic_visit(node)
        self.scopes.pop()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        if not _CAP_WORDS.fullmatch(_bare(node.name)):
            self.report(node, "Class", node.name, "CapWords (MOR, Channel)")
        self.scopes.append("class")
        self.generic_visit(node)
        self.scopes.pop()

    def visit_Name(self, node: ast.Name) -> None:
        if not isinstance(node.ctx, ast.Store) or dunder(node.id):
            return
        scope = self.scopes[-1]
        bare = _bare(node.id)
        if scope == "function":
            if not _isvariablename(node.id):
                self.report(node, "Variable", node.id, "lowerCamelCase (windowLength)")
        elif scope == "class":
            if not (_isvariablename(node.id) or _UPPER_SNAKE.fullmatch(bare)):
                self.report(
                    node, "Attribute", node.id, "lowerCamelCase, or an UPPER_SNAKE constant"
                )
        elif not (
            _isvariablename(node.id) or _UPPER_SNAKE.fullmatch(bare) or _CAP_WORDS.fullmatch(bare)
        ):
            self.report(
                node, "Name", node.id, "lowerCamelCase, an UPPER_SNAKE constant or a CapWords type"
            )

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.name and not _isvariablename(node.name):
            self.report(node, "Variable", node.name, "lowerCamelCase (windowLength)")
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if (
            isinstance(node.ctx, ast.Store)
            and isinstance(node.value, ast.Name)
            and node.value.id == "self"
            and not dunder(node.attr)
            and not _isvariablename(node.attr)
        ):
            self.report(node, "Attribute", node.attr, "lowerCamelCase (windowLength)")
        self.generic_visit(node)


def check(module: Module, package: Package) -> list[Finding]:
    """Report every name in the module that breaks the naming rule of its kind.

    Args:
        module: The module to check.
        package: The package it belongs to.

    Returns:
        The findings.
    """
    findings = []
    if not _MODULE.fullmatch(_bare(module.shortName)):
        findings.append(
            module.finding(
                CHECK,
                None,
                f"Module {module.shortName!r} is not lowercase run together. Rename the file.",
            )
        )
    visitor = _Visitor(module)
    visitor.visit(module.tree)
    return findings + visitor.findings
