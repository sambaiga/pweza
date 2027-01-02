"""The geometry of the raincloud options of the strip chart: a half density and a box for each category."""

import numpy as np
import pandas as pd

from pweza.densities import density_grid, gaussian_density

CLOUD_WIDTH = 0.38  # horizontal reach of the tallest part of a cloud, in category units
CLOUD_GAP = 0.06  # space between the axis of a category and the flat side of its cloud
GRID_SIZE = 120
WHISKER_SPREAD = 1.5  # whiskers reach the furthest observation within this many interquartile ranges of the box


def cloud_polygons(positions: pd.Series, values: pd.Series) -> pd.DataFrame:
    """The closed outline of a half density for each category, drawn to the left of the category's position.

    The densities share one height scale, so a category with a wider spread has a flatter and longer cloud, and
    the tallest cloud reaches ``CLOUD_WIDTH``.

    Args:
        positions: The category position of each observation, counting from 1.
        values: The observations.

    Returns:
        One row per outline vertex, with ``position``, ``x`` and ``y``.

    Raises:
        ValueError: If a category has fewer than two observations, so that no density can be drawn.

    Examples:
        >>> outline = cloud_polygons(pd.Series([1] * 5), pd.Series([1.0, 2, 3, 4, 5]))
        >>> bool((outline["x"] <= 1 - CLOUD_GAP + 1e-9).all())
        True
    """
    grids, heights = {}, {}
    for position, sample in values.groupby(positions):
        if len(sample) < 2:
            raise ValueError(f"category {position} has {len(sample)} observation; a cloud needs at least two")
        grid = density_grid(sample.to_numpy(), points=GRID_SIZE)
        grids[position], heights[position] = grid, gaussian_density(sample.to_numpy(), grid)
    tallest = max(height.max() for height in heights.values())
    frames = []
    for position, grid in grids.items():
        edge = position - CLOUD_GAP
        reach = edge - CLOUD_WIDTH * heights[position] / tallest
        frames.append(
            pd.DataFrame(
                {
                    "position": position,
                    "x": np.concatenate([[edge], reach, [edge]]),
                    "y": np.concatenate([[grid[0]], grid, [grid[-1]]]),
                }
            )
        )
    return pd.concat(frames, ignore_index=True)


def box_summary(positions: pd.Series, values: pd.Series) -> pd.DataFrame:
    """The quartiles, the median and the whisker ends of each category.

    Args:
        positions: The category position of each observation, counting from 1.
        values: The observations.

    Returns:
        One row per category, with ``position``, ``low`` and ``high`` (the whisker ends), ``first`` and ``third``
        (the quartiles) and ``median``.

    Examples:
        >>> box_summary(pd.Series([1] * 5), pd.Series([1.0, 2, 3, 4, 5]))["median"].tolist()
        [3.0]
    """
    rows = []
    for position, sample in values.groupby(positions):
        first, median, third = sample.quantile([0.25, 0.5, 0.75])
        reach = WHISKER_SPREAD * (third - first)
        rows.append(
            {
                "position": position,
                "low": sample[sample >= first - reach].min(),
                "high": sample[sample <= third + reach].max(),
                "first": first,
                "third": third,
                "median": median,
            }
        )
    return pd.DataFrame(rows)
