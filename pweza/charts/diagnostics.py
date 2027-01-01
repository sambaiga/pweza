"""Charts of calibration: observed coverage against its binomial band, and the ECDF difference of PIT values."""

from typing import Any

import numpy as np
import pandas as pd

from pweza.calibration import DEFAULT_LEVEL, binomial_band, ecdf_difference, simultaneous_band
from pweza.charts.line import line
from pweza.charts.preparation import check_columns, first_seen
from pweza.errors import UnsupportedFeatureError
from pweza.style import Style

GRID_POINTS = 101  # evaluation points of the ECDF difference, 0 to 1 in steps of 0.01


def coverage(
    frame: pd.DataFrame,
    horizontal: str,
    observed: str,
    count: str,
    nominal: float,
    *,
    by: str | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str | None = None,
    ylabel: str | None = "Coverage",
    size: str | float = "column",
    aspect: float | None = None,
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw the observed coverage of an interval against the range it may take when it is calibrated.

    The nominal level is a dotted reference line. Around it is a band of plus and minus 1.96 standard deviations of
    the observed coverage of ``n`` independent outcomes, ``sqrt(nominal * (1 - nominal) / n)``, computed at each
    point from its own count, so a point that rests on few outcomes has a wide band. A line that leaves the band is
    miscalibrated at that point by more than chance explains.

    Args:
        frame: One row per point and group, in plotting order.
        horizontal: Column of the horizontal axis, such as the hour of the day.
        observed: Column of the observed coverage, between 0 and 1.
        count: Column of the number of outcomes behind each observed coverage.
        nominal: The nominal level of the interval, strictly between 0 and 1.
        by: Column naming the groups, such as models; the band is drawn for the first group.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; the capitalised column name when omitted.
        ylabel: The vertical axis title.
        size: A size name or a fraction of the text width.
        aspect: Width over height of the plotting area.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        ValueError: If ``nominal`` is not strictly between 0 and 1 or a count is not positive.
    """
    check_columns(frame, {"horizontal": horizontal, "observed": observed, "count": count, **({"by": by} if by else {})})
    lower, upper = binomial_band(nominal, frame[count])
    banded = frame.assign(band_lower=lower, band_upper=upper)
    if by:
        first = first_seen(frame[by])[0]
        outside = banded[by].astype(str) != first
        banded.loc[outside, ["band_lower", "band_upper"]] = np.nan
    return line(
        banded,
        horizontal,
        observed,
        by=by,
        lower="band_lower",
        upper="band_upper",
        reference=nominal,
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel=ylabel,
        size=size,
        aspect=aspect,
        backend=backend,
        style=style,
    )


def pit_ecdf(
    frame: pd.DataFrame,
    value: str,
    *,
    by: str | None = None,
    level: float = DEFAULT_LEVEL,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str = "Probability integral transform",
    ylabel: str = "ECDF minus uniform",
    size: str | float = "column",
    aspect: float | None = None,
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw the empirical distribution of PIT values minus the uniform distribution, inside a simultaneous band.

    The PIT values of a calibrated forecast are uniform, so their ECDF minus the identity stays near zero. The band
    holds a uniform sample of the same size inside it at every point together with probability ``level``, so a curve
    that leaves it is not uniform. A curve below zero on the left and above it on the right means the PIT values are
    bunched towards the middle, that is, the forecast distribution is too wide; the opposite shape means it is too
    narrow. With groups of different sizes the band is that of the smallest group, which is the widest.

    Args:
        frame: One row per PIT value, with its group when ``by`` is given.
        value: Column of the PIT values, in the unit interval.
        by: Column naming the groups, such as models.
        level: Probability that a uniform sample stays inside the band everywhere.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title.
        ylabel: The vertical axis title.
        size: A size name or a fraction of the text width.
        aspect: Width over height of the plotting area.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        ValueError: If a value is outside the unit interval or ``level`` is not strictly between 0 and 1.
        UnsupportedFeatureError: If more than four groups are given.
    """
    check_columns(frame, {"value": value, **({"by": by} if by else {})})
    groups = first_seen(frame[by]) if by else ["all"]
    if len(groups) > 4:
        raise UnsupportedFeatureError("a PIT chart draws at most four groups; facet or filter the rest")
    grid = np.linspace(0.0, 1.0, GRID_POINTS)
    parts = []
    for name in groups:
        values = frame[value] if not by else frame.loc[frame[by].astype(str) == name, value]
        parts.append(pd.DataFrame({"z": grid, "difference": ecdf_difference(values, grid), "group": name}))
    smallest = min(len(frame) if not by else int((frame[by].astype(str) == name).sum()) for name in groups)
    lower, upper = simultaneous_band(smallest, grid, level=level)
    curves = pd.concat(parts, ignore_index=True)
    curves["band_lower"] = np.nan
    curves["band_upper"] = np.nan
    first = curves["group"] == groups[0]
    curves.loc[first, "band_lower"] = lower
    curves.loc[first, "band_upper"] = upper
    return line(
        curves,
        "z",
        "difference",
        by="group" if by else None,
        lower="band_lower",
        upper="band_upper",
        reference=0.0,
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel=ylabel,
        size=size,
        aspect=aspect,
        backend=backend,
        style=style,
    )
