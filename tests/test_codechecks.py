"""The code checks: each passes on the package and fails on a small example made to break it.

An example is source text given the module name it would have in the package, which decides the
rules that apply: a module under ``pymortools._static`` is a static module. Each example breaks
one rule, and the tests check that only the check for that rule reports it.
"""

import textwrap
from pathlib import Path

from tools.checkdeviation import checkdeviation
from tools.runchecks import runchecks
from tools.source import Finding, loadpackage, loadsource

PACKAGE = loadpackage(Path(__file__).parents[1] / "src" / "pymortools")

STATIC = "pymortools._static.example"
METHODS = "pymortools._methods.example"
ERRORS = "pymortools.errors.exampleerror"


def findings(source: str, moduleName: str = STATIC) -> list[Finding]:
    module = loadsource(textwrap.dedent(source), moduleName)
    return runchecks(PACKAGE, [module])


def failing(source: str, moduleName: str = STATIC) -> set[str]:
    """The names of the checks that report something in the source."""
    return {finding.check for finding in findings(source, moduleName)}


# The package itself


def test_runchecks_passesonpackage() -> None:
    reported = runchecks(PACKAGE, PACKAGE.modules)
    assert reported == [], "\n".join(str(finding) for finding in reported)


def test_loadpackage_findserrorclasses() -> None:
    assert {"MORError", "MORWarning"} <= PACKAGE.errorNames


# Naming


def test_checknaming_failsonsnakecaseargument() -> None:
    source = '''
        __all__ = ["smoothfrom"]


        def smoothfrom(values: list[float], window_length: int) -> list[float]:
            """Smooth the values."""
            return values
    '''
    assert failing(source) == {"naming"}


def test_checknaming_failsonsnakecasefunction() -> None:
    source = '''
        __all__ = ["derive_salinity"]


        def derive_salinity() -> None:
            """Derive salinity."""
    '''
    assert failing(source) == {"naming"}


def test_checknaming_failsoncamelcasefunction() -> None:
    source = '''
        __all__ = ["deriveSalinity"]


        def deriveSalinity() -> None:
            """Derive salinity."""
    '''
    assert failing(source) == {"naming"}


def test_checknaming_acceptscapitalisedacronyms() -> None:
    source = '''
        __all__ = ["deriveSA", "calculateCTlag", "generate2D", "MOR2CSV", "inairO2calibration"]


        def deriveSA() -> None:
            """Derive absolute salinity."""


        def calculateCTlag() -> None:
            """Calculate the lag."""


        def generate2D() -> None:
            """Generate a 2D array."""


        def MOR2CSV() -> None:
            """Write CSV."""


        def inairO2calibration() -> None:
            """Calibrate in air."""
    '''
    assert failing(source) == set()


def test_checknaming_failsonsnakecaseprivatefunction() -> None:
    source = '''
        def _resolve_schedule() -> None:
            """Resolve the schedule."""
    '''
    assert failing(source) == {"naming"}


def test_checknaming_failsonsnakecaselocal() -> None:
    source = '''
        def _smooth(values: list[float]) -> list[float]:
            """Smooth the values."""
            smoothed_values = values
            return smoothed_values
    '''
    assert failing(source) == {"naming"}


def test_checknaming_failsonsnakecaseattribute() -> None:
    source = '''
        class _Window:
            """A window."""

            def __init__(self) -> None:
                self.window_length = 3
    '''
    assert failing(source) == {"naming"}


def test_checknaming_acceptsmornamemarker() -> None:
    source = '''
        class _Device:
            """A device, with fields spelled as the file spells them."""

            device_label: str  # mor-name
            serialID: str
    '''
    assert failing(source) == set()


def test_checknaming_failsonsnakecaseclassfieldwithoutmarker() -> None:
    source = '''
        class _Device:
            """A device."""

            device_label: str
    '''
    assert failing(source) == {"naming"}


def test_checknaming_acceptsconstantsanddunders() -> None:
    source = """
        _MAX_GAP = 3
        __all__: list[str] = []
    """
    assert failing(source) == set()


def test_checknaming_failsonsnakecasemodule() -> None:
    assert failing("", "pymortools._static.sea_water") == {"naming"}


def test_checknaming_failsonlowercaseclass() -> None:
    source = '''
        class _window:
            """A window."""
    '''
    assert failing(source) == {"naming"}


# Public and private


def test_checkpublic_failsonpublichelper() -> None:
    source = '''
        __all__ = ["smoothfrom"]


        def smoothfrom(values: list[float]) -> list[float]:
            """Smooth the values."""
            return values


        def padends(values: list[float]) -> list[float]:
            """Pad the ends of the values."""
            return values
    '''
    assert failing(source) == {"public"}


def test_checkpublic_failsonpublicconstant() -> None:
    assert failing("MAX_GAP = 3\n") == {"public"}


def test_checkpublic_acceptsprivatehelper() -> None:
    source = '''
        __all__ = ["smoothfrom"]


        def smoothfrom(values: list[float]) -> list[float]:
            """Smooth the values."""
            return values


        def _padends(values: list[float]) -> list[float]:
            return values
    '''
    assert failing(source) == set()


def test_checkpublic_failsonpublicmodule() -> None:
    assert failing("", "pymortools.reader") == {"public"}


# Loops over samples


def test_checkloops_failsonloopoversamples() -> None:
    source = '''
        __all__ = ["despikefrom"]


        def despikefrom(values: list[float]) -> list[float]:
            """Remove spikes."""
            result = []
            for value in values:
                result.append(value)
            return result
    '''
    assert failing(source) == {"loops"}


def test_checkloops_failsonwhileloop() -> None:
    source = """
        def _scan(values: list[float]) -> int:
            index = 0
            while index < len(values):
                index += 1
            return index
    """
    assert failing(source) == {"loops"}


def test_checkloops_failsoncomprehension() -> None:
    source = """
        def _double(values: list[float]) -> list[float]:
            return [value * 2 for value in values]
    """
    assert failing(source) == {"loops"}


def test_checkloops_failsonvectorize() -> None:
    source = """
        import numpy as np


        def _double(values: np.ndarray) -> np.ndarray:
            return np.vectorize(lambda value: value * 2)(values)
    """
    assert failing(source) == {"loops"}


def test_checkloops_acceptsmarkedloop() -> None:
    source = """
        def _eachcast(casts: list[slice]) -> int:
            count = 0
            for cast in casts:  # loop allowed: one pass per cast
                count += 1
            return count
    """
    assert failing(source) == set()


def test_checkloops_failsonmarkerwithoutreason() -> None:
    source = """
        def _eachcast(casts: list[slice]) -> int:
            count = 0
            for cast in casts:  # loop allowed:
                count += 1
            return count
    """
    assert failing(source) == {"loops"}


def test_checkloops_acceptsloopoutsidestatic() -> None:
    source = """
        def _eachschedule(schedules: list[str]) -> int:
            count = 0
            for schedule in schedules:
                count += 1
            return count
    """
    assert failing(source, METHODS) == set()


# Imports of static modules


def test_checkimports_failsonstaticimportfrompackage() -> None:
    source = """
        from pymortools._mor import MOR
    """
    assert failing(source) == {"imports"}


def test_checkimports_failsonrelativeimport() -> None:
    source = """
        from . import seawater
    """
    assert failing(source) == {"imports"}


def test_checkimports_failsonimportofpackage() -> None:
    source = """
        import pymortools
    """
    assert failing(source) == {"imports"}


def test_checkimports_acceptserrors() -> None:
    source = """
        import numpy as np

        import pymortools.errors
        from pymortools import errors
        from pymortools.errors import MORError
    """
    assert failing(source) == set()


def test_checkimports_acceptspackageimportinmethods() -> None:
    source = """
        from pymortools._static import seawater
    """
    assert failing(source, METHODS) == set()


def test_checkimports_failsonerrorsimportingpackage() -> None:
    source = '''
        from pymortools._mor import MOR
        from pymortools.errors.morerror import MORError


        class ExampleError(MORError):
            """An example.

            When:
                Never.

            What to do:
                Nothing.
            """
    '''
    assert failing(source, ERRORS) == {"imports"}


# Named errors and warnings


def test_checkerrors_failsonunnamedexception() -> None:
    source = """
        def _check(values: list[float]) -> None:
            if not values:
                raise ValueError("Give at least one value.")
    """
    assert failing(source) == {"errors"}


def test_checkerrors_acceptsnamederror() -> None:
    source = """
        from pymortools import errors
        from pymortools.errors import MORError


        def _check(values: list[float]) -> None:
            if not values:
                raise MORError("Give at least one value.")
            if len(values) > 9:
                raise errors.MORError("Give at most nine values.") from None
    """
    assert failing(source) == set()


def test_checkerrors_acceptsreraise() -> None:
    source = """
        def _check(values: list[float]) -> None:
            try:
                values.sort()
            except TypeError as error:
                raise error
            except KeyError:
                raise
    """
    assert failing(source) == set()


def test_checkerrors_failsonwarningwithoutcategory() -> None:
    source = """
        import warnings


        def _check(values: list[float]) -> None:
            warnings.warn("Few values.")
    """
    assert failing(source) == {"errors"}


def test_checkerrors_failsonunnamedwarningcategory() -> None:
    source = """
        import warnings


        def _check(values: list[float]) -> None:
            warnings.warn("Few values.", RuntimeWarning)
    """
    assert failing(source) == {"errors"}


def test_checkerrors_acceptsnamedwarning() -> None:
    source = """
        import warnings
        from warnings import warn

        from pymortools.errors import MORWarning


        def _check(values: list[float]) -> None:
            warnings.warn("Few values.", MORWarning, stacklevel=2)
            warn("Few values.", category=MORWarning)
    """
    assert failing(source) == set()


def test_checkerrors_failsonerrorfilewithtwoclasses() -> None:
    source = '''
        from pymortools.errors.morerror import MORError


        class ExampleError(MORError):
            """An example.

            When:
                Never.

            What to do:
                Nothing.
            """


        class OtherError(MORError):
            """Another.

            When:
                Never.

            What to do:
                Nothing.
            """
    '''
    assert failing(source, ERRORS) == {"errors"}


def test_checkerrors_failsonerrorclassnamenotfilename() -> None:
    source = '''
        from pymortools.errors.morerror import MORError


        class OtherError(MORError):
            """An example.

            When:
                Never.

            What to do:
                Nothing.
            """
    '''
    assert failing(source, ERRORS) == {"errors"}


def test_checkerrors_failsonerrorclassoutsidehierarchy() -> None:
    source = '''
        class ExampleError(ValueError):
            """An example.

            When:
                Never.

            What to do:
                Nothing.
            """
    '''
    assert failing(source, ERRORS) == {"errors"}


# Docstring layout


def test_checkdocstrings_failsonsectionsoutoforder() -> None:
    source = '''
        __all__ = ["smoothfrom"]


        def smoothfrom(values: list[float]) -> list[float]:
            """Smooth the values.

            Returns:
                The smoothed values.

            Args:
                values: The values.
            """
            return values
    '''
    assert failing(source) == {"docstrings"}


def test_checkdocstrings_acceptsfullorder() -> None:
    source = '''
        __all__ = ["smoothfrom"]


        def smoothfrom(values: list[float]) -> list[float]:
            """Smooth the values.

            A running mean.

            Args:
                values: The values.

            Returns:
                The smoothed values.

            Raises:
                MORError: When there are no values.

            Example:
                >>> MOR.smoothfrom([1.0])
            """
            return values
    '''
    assert failing(source) == set()


def test_checkdocstrings_failsonsectionnotinlayout() -> None:
    source = '''
        __all__ = ["smoothfrom"]


        def smoothfrom(values: list[float]) -> list[float]:
            """Smooth the values.

            Parameters:
                values: The values.
            """
            return values
    '''
    assert failing(source) == {"docstrings"}


def test_checkdocstrings_failsonrepeatedsection() -> None:
    source = '''
        def _smooth(values: list[float]) -> list[float]:
            """Smooth the values.

            Args:
                values: The values.

            Args:
                values: Again.
            """
            return values
    '''
    assert failing(source) == {"docstrings"}


def test_checkdocstrings_failsonmissingsummary() -> None:
    source = '''
        def _smooth(values: list[float]) -> list[float]:
            """
            Args:
                values: The values.
            """
            return values
    '''
    assert failing(source) == {"docstrings"}


def test_checkdocstrings_failsonpublicfunctionwithoutdocstring() -> None:
    source = """
        __all__ = ["smoothfrom"]


        def smoothfrom(values: list[float]) -> list[float]:
            return values
    """
    assert failing(source) == {"docstrings"}


def test_checkdocstrings_failsonerrorclasswithoutwhattodo() -> None:
    source = '''
        from pymortools.errors.morerror import MORError


        class ExampleError(MORError):
            """An example.

            When:
                Never.
            """
    '''
    assert failing(source, ERRORS) == {"docstrings"}


# Deviation entries

GOOD_DEVIATION = """\
# smooth: an example difference

| | |
|---|---|
| **Functions** | `smooth` |
| **Kind** | Defect fixed |
| **Ticket** | RSKTOOLS-1 |
| **Test** | `tests/test_filters.py::test_smooth_keepslength` |

## pyRSKtools 1.3.0

The old result.

## pyMORtools

The new result.
"""


def test_checkdeviation_passesondeviationsfolder() -> None:
    folder = Path(__file__).parents[1] / "deviations"
    reported = [
        problem
        for path in sorted(folder.glob("*.md"))
        if path.name != "README.md"
        for problem in checkdeviation(path.name, path.read_text(encoding="utf-8"))
    ]
    assert reported == []


def test_checkdeviation_acceptslayout() -> None:
    assert checkdeviation("smooth-example.md", GOOD_DEVIATION) == []


def test_checkdeviation_failsonmissingfield() -> None:
    text = GOOD_DEVIATION.replace(
        "| **Test** | `tests/test_filters.py::test_smooth_keepslength` |\n", ""
    )
    assert checkdeviation("smooth-example.md", text) != []


def test_checkdeviation_failsonunknownkind() -> None:
    text = GOOD_DEVIATION.replace("Defect fixed", "Improved")
    assert checkdeviation("smooth-example.md", text) != []


def test_checkdeviation_failsondefectwithoutticket() -> None:
    text = GOOD_DEVIATION.replace("| **Ticket** | RSKTOOLS-1 |\n", "")
    assert checkdeviation("smooth-example.md", text) != []


def test_checkdeviation_failsonmissingsection() -> None:
    text = GOOD_DEVIATION.replace("## pyRSKtools 1.3.0", "## Before")
    assert checkdeviation("smooth-example.md", text) != []


def test_checkdeviation_failsonfilename() -> None:
    assert checkdeviation("Smooth Example.md", GOOD_DEVIATION) != []
