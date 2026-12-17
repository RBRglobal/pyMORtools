"""Each entry in ``deviations/`` has the layout that ``deviations/README.md`` gives.

The release notes are assembled from these entries, so each must have every field.
"""

import re
import sys
from pathlib import Path

FIELDS = ["Functions", "Kind", "Test"]
KINDS = {"Defect fixed", "Behaviour changed", "Name changed", "Removed", "Added"}
SECTIONS = ["## pyRSKtools 1.3.0", "## pyMORtools"]
_FILE_NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*\.md")
_FIELD = re.compile(r"^\| \*\*(?P<name>[^*]+)\*\* \| (?P<value>.*?) \|$", re.MULTILINE)
_TICKET = re.compile(r"RSKTOOLS-\d+")
DEVIATIONS = Path(__file__).parents[1] / "deviations"


def checkdeviation(fileName: str, text: str) -> list[str]:
    """Report what an entry lacks.

    Args:
        fileName: The entry's file name, such as ``smooth-example.md``.
        text: The entry's text.

    Returns:
        One sentence per problem; empty when the entry is complete.
    """
    problems = []
    if not _FILE_NAME.fullmatch(fileName):
        problems.append(
            f"{fileName}: name the file in lowercase words joined by hyphens, "
            "the function first (smooth-example.md)."
        )
    if not text.startswith("# "):
        problems.append(f"{fileName}: start with a title line, '# <function>: <the difference>'.")
    fields = {match["name"]: match["value"].strip() for match in _FIELD.finditer(text)}
    for name in FIELDS:
        if not fields.get(name):
            problems.append(f"{fileName}: give the field **{name}** in the table.")
    kind = fields.get("Kind", "")
    if kind and kind not in KINDS:
        problems.append(f"{fileName}: Kind is {kind!r}; use one of {', '.join(sorted(KINDS))}.")
    if kind == "Defect fixed" and not _TICKET.search(fields.get("Ticket", "")):
        problems.append(f"{fileName}: a fixed defect gives its RSKTOOLS ticket in **Ticket**.")
    for section in SECTIONS:
        if not re.search(rf"^{re.escape(section)}$", text, re.MULTILINE):
            problems.append(f"{fileName}: add the section '{section}'.")
    return problems


def main() -> int:
    """Check every entry in ``deviations/`` and print each problem.

    Returns:
        The exit status: 0 when every entry is complete, 1 otherwise.
    """
    problems = [
        problem
        for path in sorted(DEVIATIONS.glob("*.md"))
        if path.name != "README.md"
        for problem in checkdeviation(path.name, path.read_text(encoding="utf-8"))
    ]
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
