"""The base category of every warning that pyMORtools issues itself."""


class MORWarning(UserWarning):
    """A warning issued by pyMORtools through Python's ``warnings``.

    Every warning that pyMORtools issues has a subclass as its category, so one filter on
    ``MORWarning`` silences or raises them all.

    When:
        Never issued itself: only its subclasses are.

    What to do:
        Filter it with ``warnings.filterwarnings`` to treat every pyMORtools warning at once.
    """
