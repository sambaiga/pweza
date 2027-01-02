"""The sideways positions of a swarm: dots placed beside one another so that none overprints another."""

from collections.abc import Sequence

import numpy as np
import pandas as pd

DIAMETER_X = 0.11  # width of a dot, in category units
DIAMETER_Y = 0.045  # height of a dot, as a share of the range of the values
STEP_SHARE = 0.5  # spacing of the candidate positions, as a share of a dot's width


def swarm_offsets(
    values: Sequence[float] | pd.Series | np.ndarray, half_width: float, value_range: float
) -> np.ndarray:
    """Each value's distance from the axis of its category, so that no two dots overlap.

    The dots are placed from the smallest value up. Each takes the position nearest the axis, alternating sides,
    that does not touch a dot already placed; a dot that finds none within ``half_width`` takes the position of the
    least overlap. The placement is sequential, because each dot depends on those before it, and deterministic,
    so a figure is identical on every run.

    Args:
        values: The observations of one group.
        half_width: The furthest a dot may sit from the axis, in category units.
        value_range: The range of the values of the whole chart, which sets the height of a dot.

    Returns:
        The offsets, in the order of ``values``.

    Raises:
        ValueError: If ``half_width`` or ``value_range`` is not positive.

    Examples:
        >>> swarm_offsets([1.0, 1.0, 5.0], 0.4, 4.0).tolist()[2]
        0.0
    """
    if half_width <= 0 or value_range <= 0:
        raise ValueError("half_width and value_range must be positive")
    heights = np.asarray(values, dtype=float)
    offsets = np.zeros(heights.size)
    step = DIAMETER_X * STEP_SHARE
    candidates = np.array([0.0] + [sign * step * k for k in range(1, int(half_width / step) + 1) for sign in (1, -1)])
    placed: list[int] = []
    for index in np.argsort(heights, kind="stable"):
        near = [other for other in placed if abs(heights[other] - heights[index]) < DIAMETER_Y * value_range]
        if not near:
            placed.append(int(index))
            continue
        across = (candidates[:, None] - offsets[near][None, :]) / DIAMETER_X
        down = (heights[index] - heights[near])[None, :] / (DIAMETER_Y * value_range)
        overlap = np.maximum(1.0 - np.sqrt(across**2 + down**2), 0.0).sum(axis=1)
        offsets[index] = candidates[int(np.argmin(overlap))]
        placed.append(int(index))
    return offsets
