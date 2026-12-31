"""The heatmap: a value for each pair of categories, as a tile with its number printed on it."""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from pweza.charts.preparation import ChartSetup, capitalised, check_columns, column_title, first_seen, prepare
from pweza.engines.grammar import Grammar
from pweza.style import Style

LIGHT_TILE_TINT = 0.9


@dataclass(frozen=True, slots=True)
class HeatmapSpec:
    """What a heatmap draws.

    Attributes:
        horizontal: Column of the horizontal categories.
        vertical: Column of the vertical categories.
        value: Column of the tile values.
        columns: The values of ``horizontal`` in order of first appearance.
        rows: The values of ``vertical`` in order of first appearance, first row on top.
        decimals: Digits after the decimal point in the printed numbers; ``None`` prints no numbers.
    """

    horizontal: str
    vertical: str
    value: str
    columns: list[str]
    rows: list[str]
    decimals: int | None


def heatmap(
    frame: pd.DataFrame,
    horizontal: str,
    vertical: str,
    value: str,
    *,
    decimals: int | None = 2,
    title: str | None = None,
    xlabel: str | None = None,
    ylabel: str | None = None,
    size: str | float = "column",
    aspect: float | None = None,
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw ``value`` as a tile for each pair of ``horizontal`` and ``vertical``, darker for larger values.

    The tiles run from a pale tint to the subject colour, and each number is printed in ink or white,
    whichever reads better on its tile. Give one row for each pair.

    Args:
        frame: The data, one row per tile.
        horizontal: Column of the horizontal categories, left to right in order of first appearance.
        vertical: Column of the vertical categories, top to bottom in order of first appearance.
        value: Column of the tile values.
        decimals: Digits shown in each tile; ``None`` shows no numbers.
        title: The figure title.
        xlabel: The horizontal axis title; the capitalised column name by default, ``""`` to hide it.
        ylabel: The vertical axis title; the capitalised column name by default, ``""`` to hide it.
        size: A size name (``"column"``, ``"two_thirds"``, ``"half"``, ``"third"``, ``"slide"`` or ``"phone"``) or
            a fraction of the text width.
        aspect: Width over height of the plotting area; the style's aspect for this chart when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        UnknownChoiceError: If the size, style or engine is not valid.
    """
    check_columns(frame, {"horizontal": horizontal, "vertical": vertical, "value": value})
    setup = prepare(
        frame,
        {"horizontal": horizontal, "vertical": vertical, "value": value},
        title=title,
        xlabel=xlabel,
        ylabel=ylabel,
        default_horizontal=column_title(horizontal),
        default_vertical=column_title(vertical),
        size=size,
        backend=backend,
        style=style,
        aspect=aspect or cell_aspect(frame[horizontal].nunique(), frame[vertical].nunique()),
    )
    spec = HeatmapSpec(
        horizontal, vertical, value, first_seen(frame[horizontal]), first_seen(frame[vertical]), decimals
    )
    return draw_matplotlib(setup, frame, spec) if setup.backend == "matplotlib" else draw_grammar(setup, frame, spec)


CELL_SHAPE = 1.7  # width over height of a labelled cell, wide enough for a three-decimal number
CELL_ASPECTS = (1.0, 3.0)  # the flattest and the tallest matrix the chart draws


def cell_aspect(columns: int, rows: int) -> float:
    """Width over height of the plotting area of a matrix whose cells are wider than they are tall.

    Args:
        columns: Number of columns.
        rows: Number of rows.

    Returns:
        The aspect, kept between one and three so a long matrix stays readable.

    Examples:
        >>> cell_aspect(8, 4)
        3.0
    """
    return min(max(columns * CELL_SHAPE / max(rows, 1), CELL_ASPECTS[0]), CELL_ASPECTS[1])


def text_colours(values: pd.Series, ink: str, light: str) -> pd.Series:
    """The colour of the number on each tile: ``light`` on the darker half of the value range, else ``ink``.

    Args:
        values: The tile values.
        ink: Colour for pale tiles.
        light: Colour for dark tiles.

    Returns:
        One colour per value, with the index of ``values``.

    Examples:
        >>> text_colours(pd.Series([0.0, 1.0]), "#000000", "#FFFFFF").tolist()
        ['#000000', '#FFFFFF']
    """
    spread = values.max() - values.min()
    position = (values - values.min()) / spread if spread > 0 else values * 0.0
    return position.map(lambda share: light if share > 0.5 else ink)


def draw_grammar(setup: ChartSetup, frame: pd.DataFrame, spec: HeatmapSpec) -> Any:
    """Build the heatmap with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    palette = setup.style.palette
    plot = grammar.ggplot(frame, grammar.aes(x=spec.horizontal, y=spec.vertical))
    plot = plot + grammar.geom_tile(grammar.aes(fill=spec.value), color=palette.background, size=1.0)
    if spec.decimals is not None:
        shown = frame.assign(
            label=frame[spec.value].map(lambda number: f"{number:.{spec.decimals}f}"),
            ink=text_colours(frame[spec.value], palette.ink, palette.background),
        )
        for colour, part in shown.groupby("ink"):
            plot = plot + grammar.geom_text(
                grammar.aes(label="label"), data=part, color=colour, size=grammar.text_size(9)
            )
    plot = plot + grammar.scale_fill_gradient(low=palette.role_tint("subject", LIGHT_TILE_TINT), high=palette.subject)
    plot = plot + grammar.scale_x_discrete(limits=spec.columns, labels=capitalised(spec.columns))
    plot = plot + grammar.scale_y_discrete(limits=spec.rows[::-1], labels=capitalised(spec.rows[::-1]))
    return grammar.finish(plot, setup.style, setup.titles, setup.width, setup.height, legend=False)


def draw_matplotlib(setup: ChartSetup, frame: pd.DataFrame, spec: HeatmapSpec) -> Any:
    """Build the heatmap with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from matplotlib.colors import LinearSegmentedColormap

    from pweza.engines import pyplot

    palette = setup.style.palette
    keyed = frame.assign(column_key=frame[spec.horizontal].astype(str), row_key=frame[spec.vertical].astype(str))
    grid = keyed.pivot(index="row_key", columns="column_key", values=spec.value).loc[spec.rows, spec.columns]  # noqa: PD010 - pivot, unlike pivot_table, rejects duplicate tiles
    colours = (
        text_colours(pd.Series(grid.to_numpy().ravel()), palette.ink, palette.background).to_numpy().reshape(grid.shape)
    )
    colour_map = LinearSegmentedColormap.from_list(
        "pweza", [palette.role_tint("subject", LIGHT_TILE_TINT), palette.subject]
    )
    with pyplot.styled_figure(setup.style, setup.width, setup.height, setup.panel) as (figure, axes):
        axes.imshow(grid.to_numpy(), cmap=colour_map, aspect="auto")
        if spec.decimals is not None:
            for row, column in np.ndindex(grid.shape):
                text = f"{grid.to_numpy()[row, column]:.{spec.decimals}f}"
                axes.text(column, row, text, ha="center", va="center", color=colours[row, column], fontsize=9)
        axes.set_xticks(range(len(spec.columns)), capitalised(spec.columns))
        axes.set_yticks(range(len(spec.rows)), capitalised(spec.rows))
        axes.spines[:].set_visible(False)
        axes.set_xticks(np.arange(len(spec.columns) + 1) - 0.5, minor=True)
        axes.set_yticks(np.arange(len(spec.rows) + 1) - 0.5, minor=True)
        axes.grid(which="minor", visible=True, color=palette.background, linewidth=2)
        axes.tick_params(which="minor", length=0)
        pyplot.apply_titles(axes, setup.titles, setup.style)
    return figure
