"""Kernel density estimates on a grid, in numpy alone: the computation behind the density chart."""

import numpy as np
from numpy.typing import ArrayLike, NDArray

GRID_POINTS = 256
REACH = 3.0  # how many bandwidths the grid extends beyond the data


def silverman_bandwidth(values: ArrayLike) -> float:
    """The rule-of-thumb bandwidth of a Gaussian kernel: 0.9 times the smaller of the spread measures over ``n^0.2``.

    Args:
        values: The sample.

    Returns:
        The bandwidth, positive.

    Raises:
        ValueError: If the sample has fewer than two finite values.

    Examples:
        >>> round(silverman_bandwidth(np.arange(100.0)), 2)
        10.39
    """
    data = np.asarray(values, dtype=float)
    data = data[np.isfinite(data)]
    if data.size < 2:
        raise ValueError("a density needs at least two finite values")
    iqr = float(np.subtract(*np.percentile(data, [75, 25])))
    spread = min(float(data.std(ddof=1)), iqr / 1.34) if iqr > 0 else float(data.std(ddof=1))
    return max(0.9 * spread * data.size**-0.2, 1e-9)


def gaussian_density(values: ArrayLike, grid: ArrayLike, bandwidth: float | None = None) -> NDArray[np.float64]:
    """A Gaussian kernel density estimate evaluated on a grid.

    Args:
        values: The sample.
        grid: The positions at which to evaluate the density.
        bandwidth: The kernel's standard deviation; Silverman's rule when omitted.

    Returns:
        The density at each grid position; it integrates to one over the real line.

    Raises:
        ValueError: If the sample has fewer than two finite values or the bandwidth is not positive.

    Examples:
        >>> grid = np.linspace(-6, 6, 241)
        >>> bool(abs(np.trapezoid(gaussian_density(np.random.default_rng(0).normal(size=500), grid), grid) - 1) < 0.01)
        True
    """
    data = np.asarray(values, dtype=float)
    data = data[np.isfinite(data)]
    width = silverman_bandwidth(data) if bandwidth is None else bandwidth
    if width <= 0:
        raise ValueError(f"the bandwidth must be positive, got {width}")
    positions = np.asarray(grid, dtype=float)
    density = np.zeros(positions.size)
    for chunk in np.array_split(data, max(data.size // 512, 1)):  # bounded memory for a long sample
        scaled = (positions[:, None] - chunk[None, :]) / width
        density += np.exp(-0.5 * scaled**2).sum(axis=1)
    return density / (data.size * width * np.sqrt(2 * np.pi))


def density_grid(values: ArrayLike, bandwidth: float | None = None, points: int = GRID_POINTS) -> NDArray[np.float64]:
    """A grid that covers the sample and a few bandwidths beyond it.

    Args:
        values: The sample, possibly of several groups pooled.
        bandwidth: The kernel's standard deviation; Silverman's rule when omitted.
        points: The number of grid positions.

    Returns:
        The grid, increasing.

    Examples:
        >>> grid = density_grid([0.0, 1.0, 2.0], bandwidth=0.5)
        >>> float(grid[0]), float(grid[-1])
        (-1.5, 3.5)
    """
    data = np.asarray(values, dtype=float)
    data = data[np.isfinite(data)]
    width = silverman_bandwidth(data) if bandwidth is None else bandwidth
    return np.linspace(data.min() - REACH * width, data.max() + REACH * width, points)
