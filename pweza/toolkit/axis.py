"""Round limits and ticks, and the lines of an axis, for the axes of a user's own matplotlib figure."""

from typing import Any

from pweza.axes import AxisLimits, nice_limits


def set_value_axis(axes: Any, *values: Any, horizontal: bool = False, **rules: Any) -> AxisLimits | None:
    """Set the limits and ticks of the value axis at round values round the data, by the same rule as the charts.

    Args:
        axes: The axes.
        *values: Every array the axis shows.
        horizontal: Set the horizontal axis and not the vertical one.
        **rules: ``padding``, ``intervals``, ``from_zero``, ``unit_interval``, ``floor`` and ``cap`` of
            :func:`pweza.axes.nice_limits`.

    Returns:
        The limits set, or ``None`` when there was nothing finite to show and the limits were left as they were.
    """
    import numpy as np

    from pweza.engines.pyplot import set_value_ticks

    arrays = [np.asarray(array, dtype=float) for array in values if np.size(array)]
    if not arrays or not np.all(np.isfinite(np.concatenate([array.ravel() for array in arrays]))):
        return None
    limits = nice_limits(*arrays, **rules)
    (axes.set_xlim if horizontal else axes.set_ylim)(limits.bottom, limits.top)
    set_value_ticks(axes, limits, horizontal=horizontal)
    return limits


def tidy(axes: Any) -> None:
    """Keep the left and bottom lines only, with ticks pointing out and no minor ticks.

    Args:
        axes: The axes.
    """
    for side in ("top", "right"):
        axes.spines[side].set_visible(False)
    axes.tick_params(direction="out")
    axes.minorticks_off()


def despine(axes: Any, *, left: bool = False, bottom: bool = False) -> None:
    """Hide the left or the bottom line of an axis with its ticks.

    Args:
        axes: The axes.
        left: Hide the left line and its ticks.
        bottom: Hide the bottom line and its ticks.
    """
    for hidden, side, tick in ((left, "left", "left"), (bottom, "bottom", "bottom")):
        if hidden:
            axes.spines[side].set_visible(False)
            axes.tick_params(which="both", **{tick: False})
