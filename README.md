# pyMORtools

The Python toolbox for `.mor` files written by Morris, for fourth-generation RBR instruments. It
keeps the public API of pyRSKtools 1.3.0.

pyMORtools is being built; this version has no functions yet.

## Install

Python 3.11 or later.

```sh
pip install .            # the toolbox: numpy, scipy, gsw
pip install ".[plot]"    # with plotting: matplotlib, cmocean
```

```python
import pymortools

pymortools.MOR             # the class that holds one dataset
pymortools.__version__
```

## Develop

```sh
python -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Every pull request must pass these, as CI runs them on Windows, macOS and Linux:

```sh
pytest                              # the tests, the code checks included
black --check .                     # format: Black, 100 columns
mypy                                # types
```

`python -m tools.runchecks` runs the code checks alone and prints each finding. The checks read
the source under `src/pymortools` and refuse:

| Check | Refuses |
|---|---|
| `tools/checknaming.py` | A function not lowercase run together (`derivesalinity`, `deriveSA`); an argument, variable or attribute not lowerCamelCase (`windowLength`); a class not CapWords; a constant not `UPPER_SNAKE` |
| `tools/checkpublic.py` | A name without a leading underscore that its module does not list in `__all__` |
| `tools/checkloops.py` | A Python loop in a static module |
| `tools/checkimports.py` | A static module that imports from the package anything but `pymortools.errors` |
| `tools/checkerrors.py` | A `raise` or a warning whose class is not in `errors/` |
| `tools/checkdocstrings.py` | A docstring whose sections are not `Args`, `Returns`, `Raises`, `Example`, in that order |
| `tools/checkdeviation.py` | An entry in `deviations/` without the layout of `deviations/README.md` |

`tests/test_codechecks.py` holds a small example that breaks each rule, and checks that its check
refuses it. A test is named `test_<function>_<behaviour>` and lives in `tests/test_<area>.py`.

Two comments let a line through a check, and a reviewer reads each one:

- `# mor-name` on a line whose name is spelled as the `.mor` file spells it, such as
  `group_label: str  # mor-name`.
- `# loop allowed: <reason>` on a loop in a static module that does not visit samples one at a
  time, such as `for cast in casts:  # loop allowed: one pass per cast`.

## Where things go

```
src/pymortools/
    __init__.py        MOR and __version__: the whole public API at the top
    _mor.py            the MOR class, which collects its methods from the families
    _methods/          the methods, one module per family
    _static/           the static methods, one module per family
    _model/            the data model
    _reader/           the reader of .mor files
    _schema/           what the reader needs of the MOR schema
    errors/            each error and warning, one module each
deviations/            each difference from pyRSKtools 1.3.0, one file each
tools/                 the code checks
tests/                 the tests
```

No shared file is edited to add one of these:

- **A method** goes in `src/pymortools/_methods/<family>.py`, listed in that module's
  `__all__`. `MOR` adds every name in `__all__` as a method. A method finds its inputs on the
  object, calls its static method and stores the result; it does no numerics itself.
- **Its static method** goes in `src/pymortools/_static/<family>.py`, named as the method with
  `from` appended (`derivesalinityfrom`) and listed in `__all__`. `MOR` adds it as a static
  method. It takes arrays and scalars and returns arrays, works on whole arrays with numpy, and
  imports nothing from the package but `pymortools.errors`.
- **An error or a warning** is one module in `src/pymortools/errors/`, named as its class in
  lowercase (`morerror.py` holds `MORError`). The class derives from `MORError` or `MORWarning`,
  or from a subclass of one, and from the built-in that fits (`class MORValueError(MORError,
  ValueError)`). Its docstring has a summary line, a description, and the sections `When:` and
  `What to do:`. `pymortools.errors` exports it. Raise it with a message that says what to do;
  issue a warning with `warnings.warn(message, Category)`, never `print`.
- **A deviation entry** is one file in `deviations/`, in the layout that
  `deviations/README.md` gives. A fixed defect of pyRSKtools has its entry and a test that
  would have caught it.

The families of static methods are seawater, filters, corrections, profiles and binning; a
method's family module has the same name in `_methods/`. Export and plotting have modules of
their own. One module has one responsibility, and none is named `utils` or `other`.
Plotting libraries are imported inside the plotting functions, never at the top of a module:
`import pymortools` loads neither matplotlib nor cmocean.

## Licence

Apache 2.0. See `LICENSE`.
