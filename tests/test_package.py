"""The package as a user imports it, and the way MOR collects its methods."""

import re
import subprocess
import sys
import types

import pymortools
from pymortools import _mor


def test_import_givesmorclass() -> None:
    assert isinstance(pymortools.MOR, type)
    assert pymortools.MOR.__name__ == "MOR"


def test_import_givesversion() -> None:
    assert re.fullmatch(r"\d+\.\d+\.\d+(\.dev\d+|rc\d+)?", pymortools.__version__)


def test_import_loadsnoplottinglibrary() -> None:
    # A fresh interpreter, so that no other test has loaded matplotlib first.
    code = (
        "import sys, pymortools\n"
        "print(','.join(m for m in ('matplotlib', 'cmocean') if m in sys.modules))"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == ""


def test_import_exportsonlypublicnames() -> None:
    assert sorted(pymortools.__all__) == ["MOR", "__version__"]


def test_collectmethods_addsmethodsandstaticmethods() -> None:
    def derivething(self: object) -> str:
        return "method"

    def derivethingfrom(value: int) -> int:
        return value + 1

    methodFamily = types.ModuleType("family")
    methodFamily.__all__ = ["derivething"]  # type: ignore[attr-defined]
    methodFamily.derivething = derivething  # type: ignore[attr-defined]
    staticFamily = types.ModuleType("family")
    staticFamily.__all__ = ["derivethingfrom"]  # type: ignore[attr-defined]
    staticFamily.derivethingfrom = derivethingfrom  # type: ignore[attr-defined]

    class Target:
        pass

    names = _mor._collectmethods(
        Target, methodFamilies=[methodFamily], staticFamilies=[staticFamily]
    )

    assert names == ["derivething", "derivethingfrom"]
    assert Target().derivething() == "method"  # type: ignore[attr-defined]
    assert Target.derivethingfrom(1) == 2  # type: ignore[attr-defined]


def test_collectmethods_familynamesareunique() -> None:
    names = _mor._collectmethods(
        type("Target", (), {}),
        methodFamilies=_mor._families("pymortools._methods"),
        staticFamilies=_mor._families("pymortools._static"),
    )
    assert len(names) == len(set(names))


def test_errors_givesbaseclasses() -> None:
    from pymortools.errors import MORError, MORWarning

    assert issubclass(MORError, Exception)
    assert issubclass(MORWarning, UserWarning)


def test_errors_exportsoneclassperfile() -> None:
    import pkgutil

    import pymortools.errors

    moduleNames = [info.name for info in pkgutil.iter_modules(pymortools.errors.__path__)]
    classNames = sorted(pymortools.errors.__all__)
    assert sorted(name.lower() for name in classNames) == sorted(moduleNames)
    for name in classNames:
        assert getattr(pymortools.errors, name).__module__ == f"pymortools.errors.{name.lower()}"
