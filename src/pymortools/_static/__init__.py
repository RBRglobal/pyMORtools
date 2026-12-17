"""The static methods, one module per family.

Each module lists in ``__all__`` the static methods it adds to ``MOR``, named as their method
with ``from`` appended. A module here imports nothing from the package but ``pymortools.errors``,
and does not loop over samples in Python.
"""
