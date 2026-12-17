"""Run every code check over the package and report what they find.

Usage, from the repository's root::

    python -m tools.runchecks

It exits with status 1 when a check finds something. The tests run the same checks.
"""

import sys
from collections.abc import Callable, Iterable
from pathlib import Path

from tools import checkdocstrings, checkerrors, checkimports, checkloops, checknaming, checkpublic
from tools.source import Finding, Module, Package, loadpackage

CHECKS: list[Callable[[Module, Package], list[Finding]]] = [
    checknaming.check,
    checkpublic.check,
    checkloops.check,
    checkimports.check,
    checkerrors.check,
    checkdocstrings.check,
]
PACKAGE_ROOT = Path(__file__).parents[1] / "src" / "pymortools"


def runchecks(package: Package, modules: Iterable[Module]) -> list[Finding]:
    """Run every check over some modules.

    Args:
        package: The package, which gives the checks the names of the errors.
        modules: The modules to check: those of the package, or an example.

    Returns:
        The findings of every check, by module and line.
    """
    findings = [
        finding for module in modules for check in CHECKS for finding in check(module, package)
    ]
    return sorted(findings, key=lambda finding: (finding.moduleName, finding.line, finding.check))


def main() -> int:
    """Check the package and print each finding.

    Returns:
        The exit status: 0 when nothing is found, 1 otherwise.
    """
    package = loadpackage(PACKAGE_ROOT)
    findings = runchecks(package, package.modules)
    for finding in findings:
        print(finding)
    print(f"{len(findings)} findings in {len(package.modules)} modules.")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
