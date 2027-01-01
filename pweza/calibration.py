"""Pure computation behind the calibration charts: a binomial band, the ECDF difference and its simultaneous band.

A calibrated probabilistic forecast gives probability integral transform (PIT) values that are uniform on the unit
interval, and an interval of nominal level ``p`` covers the outcome with probability ``p``. These functions compute
the reference a chart draws against, with no drawing library and no pandas.
"""

import numpy as np
from numpy.typing import ArrayLike, NDArray

DEFAULT_LEVEL = 0.95
DEFAULT_SIMULATIONS = 2000
DEFAULT_SEED = 0
Z_SCORE_95 = 1.959963984540054  # two-sided 95 % point of the standard normal distribution


def binomial_band(nominal: float, counts: ArrayLike, z_score: float = Z_SCORE_95) -> tuple[NDArray, NDArray]:
    """The range in which an observed coverage falls when the true coverage is the nominal level.

    For ``n`` independent outcomes the observed coverage has mean ``nominal`` and standard deviation
    ``sqrt(nominal * (1 - nominal) / n)``, so the band is ``nominal`` plus and minus ``z_score`` of those, clipped to
    the unit interval. A cell with few outcomes gets a wide band.

    Args:
        nominal: The nominal coverage, strictly between 0 and 1.
        counts: The number of outcomes behind each observed coverage.
        z_score: Width of the band in standard deviations; 1.96 for a two-sided 95 % band.

    Returns:
        The lower and the upper edge of the band, one value for each count.

    Raises:
        ValueError: If ``nominal`` is not strictly between 0 and 1 or a count is not positive.

    Examples:
        >>> lower, upper = binomial_band(0.9, [100])
        >>> round(float(lower[0]), 3), round(float(upper[0]), 3)
        (0.841, 0.959)
    """
    if not 0 < nominal < 1:
        raise ValueError(f"the nominal coverage must be strictly between 0 and 1, got {nominal}")
    sizes = np.asarray(counts, dtype=float)
    if (sizes <= 0).any():
        raise ValueError("every count must be positive")
    spread = z_score * np.sqrt(nominal * (1 - nominal) / sizes)
    return np.clip(nominal - spread, 0.0, 1.0), np.clip(nominal + spread, 0.0, 1.0)


def ecdf_difference(values: ArrayLike, grid: ArrayLike) -> NDArray:
    """The empirical distribution function of values in the unit interval minus the uniform one.

    Args:
        values: Values in the unit interval, such as PIT values.
        grid: The points at which to evaluate, in the unit interval.

    Returns:
        The difference ``F_n(z) - z`` at each grid point; zero everywhere for a perfectly uniform sample.

    Raises:
        ValueError: If there are no values or a value lies outside the unit interval.

    Examples:
        >>> [round(float(value), 2) for value in ecdf_difference([0.25, 0.75], [0.0, 0.5, 1.0])]
        [0.0, 0.0, 0.0]
    """
    sample = np.sort(np.asarray(values, dtype=float))
    if sample.size == 0:
        raise ValueError("at least one value is needed")
    if sample.min() < 0 or sample.max() > 1:
        raise ValueError("the values must lie in the unit interval")
    points = np.asarray(grid, dtype=float)
    return np.searchsorted(sample, points, side="right") / sample.size - points


def simultaneous_band(
    size: int,
    grid: ArrayLike,
    *,
    level: float = DEFAULT_LEVEL,
    simulations: int = DEFAULT_SIMULATIONS,
    seed: int = DEFAULT_SEED,
) -> tuple[NDArray, NDArray]:
    """A band for the ECDF difference of a uniform sample that holds over the whole grid at once.

    A pointwise band is crossed somewhere by a calibrated sample far more often than ``1 - level``, because many
    points are examined. Here uniform samples of the given size are simulated, and the pointwise tail probability is
    lowered, by bisection, until a fraction ``level`` of the simulated curves stay inside the band at every grid
    point together.

    Args:
        size: The number of values in the sample that the band is drawn for.
        grid: The points at which the band is evaluated, in the unit interval.
        level: The probability that a uniform sample stays inside the band everywhere.
        simulations: The number of simulated samples.
        seed: The seed of the simulation, so that the band is the same on every run.

    Returns:
        The lower and the upper edge of the band at each grid point.

    Raises:
        ValueError: If ``size`` or ``simulations`` is not positive or ``level`` is not strictly between 0 and 1.

    Examples:
        >>> lower, upper = simultaneous_band(200, [0.25, 0.5, 0.75])
        >>> bool((lower < 0).all() and (upper > 0).all())
        True
    """
    if size < 1 or simulations < 1:
        raise ValueError("size and simulations must be positive")
    if not 0 < level < 1:
        raise ValueError(f"the level must be strictly between 0 and 1, got {level}")
    points = np.asarray(grid, dtype=float)
    generator = np.random.default_rng(seed)
    draws = np.sort(generator.random((simulations, size)), axis=1)
    curves = np.stack([np.searchsorted(row, points, side="right") for row in draws]) / size - points
    low, high = 0.0, 1 - level
    tail = low
    for _ in range(30):  # the joint coverage falls as the tail grows, so bisect on the largest tail that still holds
        middle = (low + high) / 2
        lower = np.quantile(curves, middle / 2, axis=0)
        upper = np.quantile(curves, 1 - middle / 2, axis=0)
        inside = ((curves >= lower) & (curves <= upper)).all(axis=1).mean()
        if inside >= level:
            low = tail = middle
        else:
            high = middle
    return np.quantile(curves, tail / 2, axis=0), np.quantile(curves, 1 - tail / 2, axis=0)
