"""The errors and warnings that pyMORtools raises itself.

Each is one module here, named as its class in lowercase, that defines the class and says when
it is raised and what to do. This package collects them: a new error is a new module, and nothing
here changes. The package imports nothing else from pyMORtools, so every module may use it.
"""

import importlib as _importlib
import pkgutil as _pkgutil


def _collecterrors() -> dict[str, type]:
    """Find the class that each module of this package defines.

    Returns:
        The classes by name.
    """
    classes = {}
    for info in _pkgutil.iter_modules(__path__):
        module = _importlib.import_module(f"{__name__}.{info.name}")
        for name, value in vars(module).items():
            if isinstance(value, type) and value.__module__ == module.__name__:
                classes[name] = value
    return classes


_classes = _collecterrors()
globals().update(_classes)
__all__ = sorted(_classes)
