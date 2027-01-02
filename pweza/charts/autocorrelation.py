"""The autocorrelation chart: stems of the correlation at each lag, a band of no correlation and a window."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from pweza.axes import AxisLimits, horizontal_ticks, nice_limits, with_ticks
from pweza.charts.preparation import ChartSetup, check_columns, column_title, prepare
from pweza.engines.grammar import Grammar
from pweza.style import Style

MANY_LAGS = 30  # above this many lags only the retained lags carry a marker
MARKER_POINTS = 3.0  # diameter in points of the marker at the end of a stem
WINDOW_WASH = 0.88  # how pale the shaded window is: a share of white mixed into the subject colour
BAND_WASH = 0.75  # how pale the band of no correlation is, mixed into the grey


@dataclass(frozen=True, slots=True)
class AcfSpec:
    """What an autocorrelation chart draws.

    Attributes:
        lags: The lags, in the unit of the horizontal axis.
        correlations: The correlation at each lag.
        band: Half width of the band of no correlation, or ``None``.
        window: The lags ``(start, end)`` of the shaded window, or ``None``.
        retained: The lags drawn as filled markers.
        vertical: Limits and ticks of the vertical axis.
        ticks: Horizontal ticks.
    """

    lags: np.ndarray
    correlations: np.ndarray
    band: float | None
    window: tuple[float, float] | None
    retained: tuple[float, ...]
    vertical: AxisLimits
    ticks: tuple[float, ...]


def acf(
    frame: pd.DataFrame,
    lag: str,
    value: str,
    *,
    band: float | None = None,
    window: tuple[float, float] | None = None,
    retained: Sequence[float] = (),
    xticks: Sequence[float] | None = None,
    yticks: Sequence[float] | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str | None = None,
    ylabel: str = "Autocorrelation",
    size: str | float = "column",
    aspect: float | None = None,
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw the correlation of a series with its own past, one stem for each lag.

    A stem that stays inside the band of no correlation carries no information about the future; a window
    shades the lags that the model already sees, and the lags kept as inputs are marked with filled markers. Use
    :func:`pweza.summaries.autocorrelation` to compute the values from a series.

    Args:
        frame: The data, one row for each lag.
        lag: Column of the lags, in the unit written on the axis.
        value: Column of the correlation at each lag.
        band: Half width of the band of no correlation, for example ``1.96 / sqrt(n)``; none when omitted.
        window: The lags ``(start, end)`` to shade, for the look-back window of a model.
        retained: The lags to mark with a filled marker, for the lags kept as inputs.
        xticks: Horizontal tick positions; round ticks when omitted.
        yticks: Vertical tick positions; the axis widens to hold them. Round ticks when omitted.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; the capitalised column name by default, ``""`` to hide it.
        ylabel: The vertical axis title.
        size: A size name (``"column"``, ``"two_thirds"``, ``"half"``, ``"third"``, ``"slide"`` or ``"phone"``) or
            a fraction of the text width.
        aspect: Width over height of the plotting area; the style's aspect for this chart when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        ValueError: If the frame has no finite value, ``band`` is not positive or ``window`` is not ordered.
    """
    check_columns(frame, {"lag": lag, "value": value})
    kept = frame[[lag, value]].dropna()
    if kept.empty:
        raise ValueError("an autocorrelation chart needs at least one finite value")
    if band is not None and band <= 0:
        raise ValueError(f"band must be positive, got {band}")
    if window is not None and window[0] >= window[1]:
        raise ValueError(f"window must run from a lower to a higher lag, got {window}")
    lags, values = kept[lag].to_numpy(dtype=float), kept[value].to_numpy(dtype=float)
    spread = [band, -band] if band else []
    vertical = with_ticks(nice_limits(values, [0.0, *spread], floor=-1.0, cap=1.0), yticks)
    setup = prepare(
        frame,
        {"lag": lag, "value": value},
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel=ylabel,
        default_horizontal=column_title(lag),
        default_vertical=ylabel,
        size=size,
        backend=backend,
        style=style,
        kind="line",
        aspect=aspect,
    )
    spec = AcfSpec(
        lags, values, band, window, tuple(float(item) for item in retained), vertical,
        tuple(xticks) if xticks is not None else horizontal_ticks(lags),
    )  # fmt: skip
    return draw_matplotlib(setup, spec) if setup.backend == "matplotlib" else draw_grammar(setup, spec)


def markers_of(spec: AcfSpec, kept: np.ndarray, plain: str, filled: str) -> list[tuple[np.ndarray, str]]:
    """Which lags carry which marker: hollow for every lag of a short chart, and filled for the retained lags.

    Args:
        spec: What to draw.
        kept: Whether each lag is retained.
        plain: Fill of an ordinary marker.
        filled: Fill of a retained marker.

    Returns:
        Pairs of a mask over the lags and the fill of their markers.
    """
    ordinary = ~kept if len(spec.lags) <= MANY_LAGS else np.zeros_like(kept)
    return [(ordinary, plain), (kept, filled)]


def draw_grammar(setup: ChartSetup, spec: AcfSpec) -> Any:
    """Build the autocorrelation chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    style = setup.style
    palette = style.palette
    plot = grammar.ggplot()
    left, right = float(spec.lags.min()), float(spec.lags.max())
    if spec.window:
        shade = pd.DataFrame(
            {"a": [spec.window[0]], "b": [spec.window[1]], "low": [spec.vertical.bottom], "high": [spec.vertical.top]}
        )
        plot = plot + grammar.geom_rect(
            grammar.aes(xmin="a", xmax="b", ymin="low", ymax="high"),
            data=shade,
            fill=palette.wash(palette.subject, WINDOW_WASH),
            size=0,
        )
    if spec.band:
        strip = pd.DataFrame({"a": [left], "b": [right], "low": [-spec.band], "high": [spec.band]})
        plot = plot + grammar.geom_rect(
            grammar.aes(xmin="a", xmax="b", ymin="low", ymax="high"),
            data=strip,
            fill=palette.wash(palette.grey, BAND_WASH),
            size=0,
        )
    stems = pd.DataFrame({"x": spec.lags, "xend": spec.lags, "y": 0.0, "yend": spec.correlations})
    plot = plot + grammar.geom_segment(
        grammar.aes(x="x", xend="xend", y="y", yend="yend"),
        data=stems,
        color=palette.subject,
        size=grammar.line_size(style.context_width * 1.1),
    )
    kept = np.isin(spec.lags, spec.retained)
    for mask, fill in markers_of(spec, kept, palette.background, palette.subject):
        if mask.any():
            markers = pd.DataFrame({"x": spec.lags[mask], "y": spec.correlations[mask]})
            plot = plot + grammar.geom_point(
                grammar.aes(x="x", y="y"),
                data=markers,
                color=palette.subject,
                fill=fill,
                shape=grammar.hollow_circle,
                size=grammar.marker_size(MARKER_POINTS),
            )
    plot = plot + grammar.scale_x_continuous(limits=(left, right), breaks=list(spec.ticks))
    plot = plot + grammar.value_axis(spec.vertical)
    return grammar.finish(plot, style, setup.titles, setup.width, setup.height, legend=False)


def draw_matplotlib(setup: ChartSetup, spec: AcfSpec) -> Any:
    """Build the autocorrelation chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from pweza.engines import pyplot

    style = setup.style
    palette = style.palette
    with pyplot.styled_figure(style, setup.width, setup.height, setup.panel) as (figure, axes):
        if spec.window:
            axes.axvspan(*spec.window, color=palette.wash(palette.subject, WINDOW_WASH), linewidth=0, zorder=0)
        if spec.band:
            axes.axhspan(-spec.band, spec.band, color=palette.wash(palette.grey, BAND_WASH), linewidth=0, zorder=0)
        axes.vlines(spec.lags, 0.0, spec.correlations, color=palette.subject, linewidth=style.context_width * 1.1)
        kept = np.isin(spec.lags, spec.retained)
        for mask, fill in markers_of(spec, kept, palette.background, palette.subject):
            axes.scatter(
                spec.lags[mask],
                spec.correlations[mask],
                s=MARKER_POINTS**2,
                facecolors=fill,
                edgecolors=palette.subject,
                linewidths=style.context_width,
                zorder=3,
            )
        axes.set_xlim(float(spec.lags.min()), float(spec.lags.max()))
        axes.set_xticks(list(spec.ticks))
        axes.set_ylim(spec.vertical.bottom, spec.vertical.top)
        axes.set_yticks(list(spec.vertical.ticks))
        pyplot.apply_titles(axes, setup.titles, style)
    return figure
