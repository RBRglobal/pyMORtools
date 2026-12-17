# Deviations from pyRSKtools 1.3.0

pyMORtools keeps the public API of pyRSKtools 1.3.0. Where its results or behaviour differ on
purpose, one file here says how and why. The release notes list every entry. A known
defect of pyRSKtools is fixed, never copied; its entry names the defect's ticket and the test that
would have caught it.

## Layout of an entry

One Markdown file per difference, named in lowercase words joined by hyphens, the function first:
`<function>-<short-name>.md`. A difference that touches several functions is one entry that
names them all.

```markdown
# <function>: <the difference, in a few words>

| | |
|---|---|
| **Functions** | `<function>` |
| **Kind** | Defect fixed |
| **Ticket** | RSKTOOLS-<number> |
| **Test** | `tests/test_<area>.py::test_<function>_<behaviour>` |

## pyRSKtools 1.3.0

What it does, with a small example of the wrong or old result.

## pyMORtools

What it does now, and why.
```

| Field | What it holds |
|---|---|
| **Functions** | The public functions whose result or behaviour differs |
| **Kind** | One of: `Defect fixed`, `Behaviour changed`, `Name changed`, `Removed`, `Added` |
| **Ticket** | For `Defect fixed`, the RSKTOOLS ticket of the defect. Optional otherwise |
| **Test** | The test that shows the new behaviour; for a defect, the test that would have caught it |

`python -m tools.checkdeviation` checks every entry, and the tests run the same check.
