"""Staircase data: the points of a step function, ready to draw as a line or a band."""

import numpy as np
import pandas as pd

from pweza.errors import UnknownChoiceError

STEP_RULES = ("post", "pre")


def stepped(frame: pd.DataFrame, horizontal: str, *, by: str | None = None, where: str = "post") -> pd.DataFrame:
    """Turn the points of a step function into the corners of its staircase.

    Every other column (the value, the edges of a band) is carried to the corners, so a band between two step
    functions that share their breakpoints is a staircase too. With ``where="post"`` a value holds from its own
    position to the next, as an empirical distribution function does; with ``"pre"`` it holds back from its own
    position to the previous one, as a quantile function does.

    Args:
        frame: One row per breakpoint.
        horizontal: The column of the breakpoints.
        by: Column naming separate functions; each is stepped on its own, in order of first appearance.
        where: ``"post"`` or ``"pre"``.

    Returns:
        A frame with ``2n - 1`` rows for a function of ``n`` points, sorted by the breakpoints.

    Raises:
        UnknownChoiceError: If ``where`` is not ``"post"`` or ``"pre"``.

    Examples:
        >>> points = pd.DataFrame({"x": [0, 1, 2], "y": [5, 6, 7]})
        >>> stepped(points, "x")[["x", "y"]].to_numpy().tolist()
        [[0, 5], [1, 5], [1, 6], [2, 6], [2, 7]]
        >>> stepped(points, "x", where="pre")[["x", "y"]].to_numpy().tolist()
        [[0, 5], [0, 6], [1, 6], [1, 7], [2, 7]]
    """
    if where not in STEP_RULES:
        raise UnknownChoiceError("step rule", where, STEP_RULES)
    groups = [part for _, part in frame.groupby(by, sort=False)] if by else [frame]
    return pd.concat([staircase(part, horizontal, where) for part in groups], ignore_index=True)


def staircase(part: pd.DataFrame, horizontal: str, where: str) -> pd.DataFrame:
    """The corners of one step function.

    Args:
        part: The breakpoints of one function.
        horizontal: The column of the breakpoints.
        where: ``"post"`` or ``"pre"``.

    Returns:
        The corners, in order along the axis.
    """
    ordered = part.sort_values(horizontal, kind="stable")
    doubled = ordered.iloc[np.repeat(np.arange(len(ordered)), 2)].reset_index(drop=True)
    if where == "post":
        corners = doubled.iloc[:-1].copy()
        corners[horizontal] = doubled[horizontal].to_numpy()[1:]
    else:
        corners = doubled.iloc[1:].reset_index(drop=True)
        corners[horizontal] = doubled[horizontal].to_numpy()[:-1]
    return corners
