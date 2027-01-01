"""The covariance ellipse of a cloud of points: the outline that holds a chosen share of a bivariate normal sample."""

import numpy as np
import pandas as pd

ELLIPSE_POINTS = 120  # points along the outline
MINIMUM_POINTS = 3  # fewer points do not fix a covariance


def covariance_ellipse(x_values: np.ndarray, y_values: np.ndarray, level: float = 0.95) -> pd.DataFrame:
    """The outline of the ellipse that holds ``level`` of a bivariate normal with the sample's mean and covariance.

    The squared radius in standard deviations along each principal axis is ``-2 ln(1 - level)``, the quantile of the
    chi-squared distribution with two degrees of freedom, so no table is needed.

    Args:
        x_values: The horizontal values of the points.
        y_values: The vertical values of the points.
        level: The share of the distribution inside the outline, between 0 and 1.

    Returns:
        A frame with the columns ``x`` and ``y`` along the closed outline, empty when fewer than three points
        are given or the points lie on a line.

    Raises:
        ValueError: If ``level`` is not strictly between 0 and 1.

    Examples:
        >>> outline = covariance_ellipse(np.array([0.0, 1.0, 2.0, 3.0]), np.array([0.0, 2.0, 1.0, 3.0]))
        >>> len(outline)
        120
    """
    if not 0.0 < level < 1.0:
        raise ValueError(f"level must lie between 0 and 1, got {level}")
    if len(x_values) < MINIMUM_POINTS:
        return pd.DataFrame({"x": [], "y": []})
    centre = np.array([np.mean(x_values), np.mean(y_values)])
    covariance = np.cov(np.vstack([x_values, y_values]))
    variances, axes = np.linalg.eigh(covariance)
    if variances.min() <= 1e-12 * max(variances.max(), 1e-300):
        return pd.DataFrame({"x": [], "y": []})
    angle = np.linspace(0.0, 2.0 * np.pi, ELLIPSE_POINTS)
    unit = np.vstack([np.cos(angle), np.sin(angle)])
    radius = np.sqrt(-2.0 * np.log1p(-level))
    outline = centre[:, None] + axes @ (radius * np.sqrt(variances)[:, None] * unit)
    return pd.DataFrame({"x": outline[0], "y": outline[1]})
