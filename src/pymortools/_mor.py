"""The ``MOR`` class, which collects its methods from the family modules.

A family module in ``pymortools._methods`` adds the names in its ``__all__`` to ``MOR`` as
methods; one in ``pymortools._static`` adds them as static methods. A new family is a new module
in one of those packages: nothing here changes.
"""

import importlib
import pkgutil
from collections.abc import Iterable
from types import ModuleType

__all__ = ["MOR"]


class MOR:
    """One dataset from a .mor file, or built from arrays, and the methods that process it."""


def _families(packageName: str) -> list[ModuleType]:
    """Import every module of a family package, in name order.

    Args:
        packageName: The dotted name of the package, such as ``"pymortools._methods"``.

    Returns:
        The modules of the package.
    """
    package = importlib.import_module(packageName)
    moduleNames = sorted(info.name for info in pkgutil.iter_modules(package.__path__))
    return [importlib.import_module(f"{packageName}.{name}") for name in moduleNames]


def _collectmethods(
    target: type,
    methodFamilies: Iterable[ModuleType],
    staticFamilies: Iterable[ModuleType],
) -> list[str]:
    """Add the functions that family modules list in ``__all__`` to a class.

    Args:
        target: The class that receives the functions.
        methodFamilies: Modules whose functions become methods.
        staticFamilies: Modules whose functions become static methods.

    Returns:
        The names added, in the order added. A name that appears twice was added twice, the
        second replacing the first; the tests check that this never happens.
    """
    names = []
    for family in methodFamilies:
        for name in getattr(family, "__all__", []):
            setattr(target, name, getattr(family, name))
            names.append(name)
    for family in staticFamilies:
        for name in getattr(family, "__all__", []):
            setattr(target, name, staticmethod(getattr(family, name)))
            names.append(name)
    return names


_collectmethods(
    MOR,
    methodFamilies=_families("pymortools._methods"),
    staticFamilies=_families("pymortools._static"),
)
