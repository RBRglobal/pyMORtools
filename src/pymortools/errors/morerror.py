"""The base class of every error that pyMORtools raises itself."""


class MORError(Exception):
    """An error raised by pyMORtools.

    Every error that pyMORtools raises is a subclass, so one ``except MORError`` catches them
    all. Each subclass is also the built-in exception that fits it, such as ``ValueError``.

    When:
        Never raised itself: only its subclasses are.

    What to do:
        Catch it to handle every pyMORtools error at once.
    """
