"""The source the checks read: the package's modules, parsed, and what a check reports."""

import ast
from dataclasses import dataclass, field
from pathlib import Path

PACKAGE_NAME = "pymortools"
STATIC_PACKAGE = "pymortools._static"
ERRORS_PACKAGE = "pymortools.errors"


@dataclass(frozen=True)
class Finding:
    """One place where the source breaks a rule."""

    check: str
    moduleName: str
    line: int
    message: str

    def __str__(self) -> str:
        return f"{self.moduleName}:{self.line}: [{self.check}] {self.message}"


@dataclass
class Module:
    """One module of the package, parsed."""

    name: str
    tree: ast.Module
    lines: list[str]

    @property
    def shortName(self) -> str:
        """The last part of the dotted name: the file name without ``.py``."""
        return self.name.rsplit(".", 1)[-1]

    def isunder(self, packageName: str) -> bool:
        """Whether the module is the package of that name or one of its modules."""
        return self.name == packageName or self.name.startswith(packageName + ".")

    @property
    def isstatic(self) -> bool:
        """Whether the module holds static methods."""
        return self.isunder(STATIC_PACKAGE)

    @property
    def iserrorfile(self) -> bool:
        """Whether the module is one error or warning of ``pymortools.errors``."""
        return self.isunder(ERRORS_PACKAGE) and self.name != ERRORS_PACKAGE

    def comment(self, line: int) -> str:
        """The comment on a line of the source, without the ``#``; empty if there is none."""
        text = self.lines[line - 1] if 0 < line <= len(self.lines) else ""
        position = text.find("#")
        return text[position + 1 :].strip() if position >= 0 else ""

    def finding(self, check: str, node: ast.AST | None, message: str) -> Finding:
        """A finding at a node of this module, or at its first line."""
        return Finding(check, self.name, getattr(node, "lineno", 1), message)


@dataclass
class Package:
    """The package as the checks see it."""

    modules: list[Module]
    errorNames: set[str] = field(default_factory=set)


def loadsource(source: str, name: str) -> Module:
    """Parse source text as the module of that dotted name.

    Args:
        source: The text of the module.
        name: Its dotted name, such as ``"pymortools._static.seawater"``.

    Returns:
        The parsed module.
    """
    return Module(name, ast.parse(source), source.splitlines())


def loadpackage(root: Path) -> Package:
    """Parse every module of the package.

    Args:
        root: The package's folder, ``src/pymortools``.

    Returns:
        The package, with the names of the classes defined in ``errors/``.
    """
    modules = []
    for path in sorted(root.rglob("*.py")):
        parts = (PACKAGE_NAME,) + path.relative_to(root).with_suffix("").parts
        if parts[-1] == "__init__":
            parts = parts[:-1]
        modules.append(loadsource(path.read_text(encoding="utf-8"), ".".join(parts)))
    errorNames = {
        node.name
        for module in modules
        if module.iserrorfile
        for node in module.tree.body
        if isinstance(node, ast.ClassDef)
    }
    return Package(modules, errorNames)


def dunder(name: str) -> bool:
    """Whether a name is a dunder, such as ``__all__``."""
    return len(name) > 4 and name.startswith("__") and name.endswith("__")


def publicnames(module: Module) -> set[str]:
    """The names a module lists in ``__all__``, when it is a literal list or tuple."""
    for node in module.tree.body:
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign):
            targets, value = [node.target], node.value
        else:
            continue
        if any(isinstance(target, ast.Name) and target.id == "__all__" for target in targets):
            if isinstance(value, (ast.List, ast.Tuple)):
                return {
                    item.value
                    for item in value.elts
                    if isinstance(item, ast.Constant) and isinstance(item.value, str)
                }
    return set()
