"""The contour chart: a surface over two variables as bands of one hue, with its best point marked."""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from pweza.axes import AxisLimits, nice_limits
from pweza.charts.preparation import ChartSetup, check_columns, column_title, prepare
from pweza.engines.grammar import Grammar
from pweza.errors import UnknownChoiceError
from pweza.style import Style

MARK_CHOICES = ("min", "max")
MARKER_POINTS = 4.0  # diameter in points of the mark at the best point
DARKEST_SHARE = 0.0  # the highest band is the subject colour itself
PALEST_SHARE = 0.85  # the lowest band is this share of white mixed into the subject colour
MINIMUM_LEVELS = 2


@dataclass(frozen=True, slots=True)
class ContourSpec:
    """What a contour chart draws.

    Attributes:
        x_values: The distinct horizontal grid values, ascending.
        y_values: The distinct vertical grid values, ascending.
        surface: The values, one row for each vertical value and one column for each horizontal one.
        edges: The level edges, one more than there are bands.
        colours: The colour of each band, palest first.
        best: The position ``(x, y)`` of the marked point, or ``None``.
        best_label: The text written at the marked point.
        horizontal: Limits and ticks of the horizontal axis.
        vertical: Limits and ticks of the vertical axis.
    """

    x_values: np.ndarray
    y_values: np.ndarray
    surface: np.ndarray
    edges: np.ndarray
    colours: list[str]
    best: tuple[float, float] | None
    best_label: str
    horizontal: AxisLimits
    vertical: AxisLimits


def contour(
    frame: pd.DataFrame,
    x: str,
    y: str,
    z: str,
    *,
    levels: int = 6,
    mark: str | None = None,
    mark_label: str = "",
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str | None = None,
    ylabel: str | None = None,
    size: str | float = "column",
    aspect: float | None = None,
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw a surface ``z`` over ``x`` and ``y`` as filled bands of one hue, palest lowest, with its best point marked.

    The frame holds one row for each point of a complete grid. Use it for a score over two settings, such as a cost
    against two weights, where the eye looks for the valley or the peak. lets-plot and matplotlib fill the bands;
    plotnine has no contour layer, so it draws the same bands as tiles of the grid, which are finer the finer the grid.

    Args:
        frame: One row for each grid point, with every combination of the ``x`` and ``y`` values once.
        x: Column of the horizontal grid values.
        y: Column of the vertical grid values.
        z: Column of the surface values.
        levels: The number of bands.
        mark: ``"min"`` or ``"max"`` to mark the lowest or highest point with a ring in the highlight colour.
        mark_label: The text written beside the marked point.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; the capitalised column name by default, ``""`` to hide it.
        ylabel: The vertical axis title; the capitalised column name by default, ``""`` to hide it.
        size: A size name (``"column"``, ``"two_thirds"``, ``"half"``, ``"third"``, ``"slide"`` or ``"phone"``) or
            a fraction of the text width.
        aspect: Width over height of the plotting area; the style's aspect for a scatter when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        UnknownChoiceError: If ``mark`` is not ``"min"`` or ``"max"``.
        ValueError: If the frame is not a complete grid, has a missing value, or ``levels`` is below two.
    """
    check_columns(frame, {"x": x, "y": y, "z": z})
    if mark is not None and mark not in MARK_CHOICES:
        raise UnknownChoiceError("mark", mark, MARK_CHOICES)
    if levels < MINIMUM_LEVELS:
        raise ValueError(f"levels must be at least {MINIMUM_LEVELS}, got {levels}")
    if frame[[x, y, z]].isna().any().any():
        raise ValueError("a contour chart needs a value at every grid point")
    table = frame.pivot_table(index=y, columns=x, values=z, aggfunc="first").sort_index().sort_index(axis=1)
    if table.isna().any().any() or len(table) * table.shape[1] != len(frame):
        raise ValueError("the frame must hold every combination of the x and y values exactly once")
    x_values, y_values = table.columns.to_numpy(dtype=float), table.index.to_numpy(dtype=float)
    surface = table.to_numpy(dtype=float)
    setup = prepare(
        frame,
        {"x": x, "y": y, "z": z},
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel=ylabel,
        default_horizontal=column_title(x),
        default_vertical=column_title(y),
        size=size,
        backend=backend,
        style=style,
        kind="cloud",
        aspect=aspect,
    )
    palette = setup.style.palette
    shares = np.linspace(PALEST_SHARE, DARKEST_SHARE, levels)
    colours = [palette.wash(palette.subject, float(share)) for share in shares]
    edges = np.linspace(float(surface.min()), float(surface.max()), levels + 1)
    best = None
    if mark is not None:
        row, column = np.unravel_index(surface.argmin() if mark == "min" else surface.argmax(), surface.shape)
        best = (float(x_values[column]), float(y_values[row]))
    spec = ContourSpec(
        x_values,
        y_values,
        surface,
        edges,
        colours,
        best,
        mark_label,
        inside(nice_limits(x_values, padding=0.0), x_values),
        inside(nice_limits(y_values, padding=0.0), y_values),
    )
    return draw_matplotlib(setup, spec) if setup.backend == "matplotlib" else draw_grammar(setup, spec)


def inside(limits: AxisLimits, values: np.ndarray) -> AxisLimits:
    """The limits with only the ticks that lie within the grid, so that no tick lies beyond the surface.

    Args:
        limits: Limits and ticks from the values.
        values: The grid values of the axis.

    Returns:
        The limits of the grid with the ticks inside it.
    """
    low, high = float(values.min()), float(values.max())
    return AxisLimits(low, high, tuple(tick for tick in limits.ticks if low <= tick <= high))


def grid_frame(spec: ContourSpec) -> pd.DataFrame:
    """The surface as one row for each grid point, with the band of each value.

    Args:
        spec: What to draw.

    Returns:
        A frame with ``x``, ``y``, ``z`` and ``band``, the band number from 0 for the lowest.
    """
    columns, rows = np.meshgrid(spec.x_values, spec.y_values)
    bands = np.clip(np.digitize(spec.surface, spec.edges[1:-1]), 0, len(spec.colours) - 1)
    return pd.DataFrame({"x": columns.ravel(), "y": rows.ravel(), "z": spec.surface.ravel(), "band": bands.ravel()})


def draw_grammar(setup: ChartSetup, spec: ContourSpec) -> Any:
    """Build the contour chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    style = setup.style
    palette = style.palette
    grid = grid_frame(spec)
    plot = grammar.ggplot(grid, grammar.aes(x="x", y="y"))
    if grammar.pixels:
        plot = plot + grammar.geom_contourf(
            grammar.aes(z="z", fill="..level.."), bins=len(spec.colours), size=0, show_legend=False
        )
        plot = plot + grammar.scale_fill_gradientn(colors=spec.colours)
    else:
        grid = grid.assign(band=grid["band"].astype(str))
        plot = grammar.ggplot(grid, grammar.aes(x="x", y="y")) + grammar.geom_tile(grammar.aes(fill="band"))
        plot = plot + grammar.scale_fill_manual(
            values=spec.colours, limits=[str(index) for index in range(len(spec.colours))]
        )
    if spec.best:
        marker = pd.DataFrame({"x": [spec.best[0]], "y": [spec.best[1]]})
        plot = plot + grammar.geom_point(
            grammar.aes(x="x", y="y"),
            data=marker,
            color=palette.highlight,
            fill=palette.background,
            shape=grammar.hollow_circle,
            size=grammar.marker_size(MARKER_POINTS),
        )
        if spec.best_label:
            plot = plot + grammar.end_label(
                grammar.aes(x="x", y="y", label="text"),
                marker.assign(text=spec.best_label, x=spec.best[0] + 0.03 * np.ptp(spec.x_values)),
                palette.ink,
                style.label_size,
                style.font,
                palette.background,
                align="left",
            )
    plot = plot + grammar.scale_x_continuous(
        limits=(float(spec.x_values.min()), float(spec.x_values.max())),
        breaks=list(spec.horizontal.ticks),
        expand=[0, 0],
    )
    plot = plot + grammar.scale_y_continuous(
        limits=(float(spec.y_values.min()), float(spec.y_values.max())),
        breaks=list(spec.vertical.ticks),
        expand=[0, 0],
    )
    return grammar.finish(plot, style, setup.titles, setup.width, setup.height, legend=False)


def draw_matplotlib(setup: ChartSetup, spec: ContourSpec) -> Any:
    """Build the contour chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from matplotlib.patheffects import withStroke

    from pweza.engines import pyplot

    style = setup.style
    palette = style.palette
    with pyplot.styled_figure(style, setup.width, setup.height, setup.panel) as (figure, axes):
        axes.contourf(spec.x_values, spec.y_values, spec.surface, levels=spec.edges, colors=spec.colours)
        axes.contour(
            spec.x_values,
            spec.y_values,
            spec.surface,
            levels=spec.edges[1:-1],
            colors=palette.background,
            linewidths=style.context_width,
        )
        if spec.best:
            axes.scatter(
                [spec.best[0]],
                [spec.best[1]],
                s=MARKER_POINTS**2,
                facecolors=palette.background,
                edgecolors=palette.highlight,
                linewidths=style.context_width * 1.5,
                zorder=4,
            )
            if spec.best_label:
                axes.text(
                    spec.best[0] + 0.03 * np.ptp(spec.x_values),
                    spec.best[1],
                    spec.best_label,
                    ha="left",
                    va="center",
                    fontsize=style.label_size,
                    color=palette.ink,
                    path_effects=[withStroke(linewidth=2.5, foreground=palette.background)],
                )
        axes.set_xlim(float(spec.x_values.min()), float(spec.x_values.max()))
        axes.set_ylim(float(spec.y_values.min()), float(spec.y_values.max()))
        axes.set_xticks(list(spec.horizontal.ticks))
        axes.set_yticks(list(spec.vertical.ticks))
        pyplot.apply_titles(axes, setup.titles, style)
    return figure
