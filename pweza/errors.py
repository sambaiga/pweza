"""Errors of pweza: one base class, and a subclass for each way a request can be wrong."""


class PwezaError(Exception):
    """Base class of every error pweza raises on purpose."""


class UnknownChoiceError(PwezaError, ValueError):
    """A name that is not one of the valid choices; the message lists the valid ones."""

    def __init__(self, kind: str, given: object, valid: tuple[str, ...]) -> None:
        """Build the message from the kind of choice, the given value and the valid names.

        Args:
            kind: What was being chosen, for example ``"backend"``.
            given: The value that was passed.
            valid: The names that would have been accepted.
        """
        super().__init__(f"unknown {kind} {given!r}; choose one of {', '.join(valid)}")
        self.kind = kind
        self.given = given
        self.valid = valid


class EngineNotInstalledError(PwezaError, ImportError):
    """A plotting engine was asked for but its library is not installed."""

    def __init__(self, backend: str, extra: str) -> None:
        """Name the missing engine and the command that installs it.

        Args:
            backend: The engine, for example ``"plotnine"``.
            extra: The pweza extra that installs it.
        """
        super().__init__(f"the {backend} engine is not installed; run: pip install 'pweza[{extra}]'")
        self.backend = backend
        self.extra = extra


class UnsupportedFeatureError(PwezaError, NotImplementedError):
    """A chart option that the chosen engine cannot draw, where ignoring it would change the figure's meaning."""


class MissingColumnError(PwezaError, ValueError):
    """A chart was asked to use a column that the frame does not have."""

    def __init__(self, role: str, column: str, available: tuple[str, ...]) -> None:
        """Name the role, the missing column and the columns the frame has.

        Args:
            role: What the column is for, for example ``"horizontal"``.
            column: The column that was asked for.
            available: The columns of the frame.
        """
        super().__init__(f"{role} column {column!r} is not in the frame; its columns are {', '.join(available)}")
        self.role = role
        self.column = column
        self.available = available
