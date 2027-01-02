"""Checks on the data frame a chart is given, made before anything reads it."""

import pandas as pd

from pweza.errors import MissingColumnError


def check_columns(frame: pd.DataFrame, columns: dict[str, str | None]) -> None:
    """Check that every named column is in the frame, before anything reads it.

    Args:
        frame: The data.
        columns: Role to column name; roles whose column is ``None`` are optional and skipped.

    Raises:
        MissingColumnError: If a named column is not in the frame; the message lists the columns it has.

    Examples:
        >>> check_columns(pd.DataFrame({"a": [1]}), {"horizontal": "a", "by": None})
    """
    available = tuple(str(name) for name in frame.columns)
    for role, column in columns.items():
        if column is not None and column not in available:
            raise MissingColumnError(role, column, available)
