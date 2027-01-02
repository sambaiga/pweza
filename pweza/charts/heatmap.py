"""The heatmap: a value for each pair of categories, as a tile with its number printed on it."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from pweza.charts.preparation import ChartSetup, capitalised, check_columns, column_title, first_seen, prepare
from pweza.colour import contrast_ratio, sample
from pweza.engines.grammar import Grammar
from pweza.labels import crowded
from pweza.style import Style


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
        scale: The colour scale name.
        centre: The value at the middle of the scale, or ``None``.
        groups: Column naming the category that fills each tile, or ``None`` for a colour scale.
        names: The categories in order of first appearance; empty without ``groups``.
        colours: One fill colour for each category.
        from_background: Whether the sequential scale starts at the background colour.
    """

    horizontal: str
    vertical: str
    value: str
    columns: list[str]
    rows: list[str]
    decimals: int | None
    scale: str = "sequential"
    centre: float | None = None
    groups: str | None = None
    names: tuple[str, ...] = ()
    colours: tuple[str, ...] = ()
    from_background: bool = False


def heatmap(
    frame: pd.DataFrame,
    horizontal: str,
    vertical: str,
    value: str,
    *,
    decimals: int | None = 2,
    scale: str = "sequential",
    centre: float | None = None,
    fill_by: str | None = None,
    colours: Mapping[str, str] | None = None,
    from_background: bool = False,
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
    """Draw ``value`` as a tile for each pair of ``horizontal`` and ``vertical``, darker for larger values.

    The tiles follow a colour scale of the palette (``sequential`` by default: a pale tint to the subject colour),
    and each number is printed in ink or white, whichever contrasts more with its tile. Give one row for each pair.

    Args:
        frame: The data, one row per tile.
        horizontal: Column of the horizontal categories, left to right in order of first appearance.
        vertical: Column of the vertical categories, top to bottom in order of first appearance.
        value: Column of the tile values.
        decimals: Digits shown in each tile; ``None`` shows no numbers.
        scale: ``"sequential"`` for a magnitude, ``"diverging"`` for a signed quantity (centred on 0), ``"worst_best"``
            for a score where one end is better, or ``"coverage"`` for a coverage around its nominal level.
        fill_by: Column naming a category for each tile, such as which of two methods is significantly better or that
            neither is. The tiles are filled by category, with a legend, and ``value`` is only printed on them; the
            colour scale is not used. At most four categories.
        colours: The hex fill colour of each category of ``fill_by``, by name; the legend follows its order. The
            palette categories in order of first appearance when omitted.
        centre: The value at the middle of the scale, such as the nominal coverage; the scale is symmetric about it.
        from_background: Start the sequential scale at the background colour instead of a pale tint of the subject, so
            the lowest tile is blank and a sparse matrix reads as sparse. Only for the ``"sequential"`` scale.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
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
        UnknownChoiceError: If the size, style, engine or colour scale is not valid.
        ValueError: If ``from_background`` is set with a scale other than ``"sequential"`` or with ``fill_by``.
    """
    check_columns(frame, {"horizontal": horizontal, "vertical": vertical, "value": value, "fill_by": fill_by})
    setup = prepare(
        frame,
        {"horizontal": horizontal, "vertical": vertical, "value": value},
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel=ylabel,
        default_horizontal=column_title(horizontal),
        default_vertical=column_title(vertical),
        size=size,
        row_names=frame[vertical],
        backend=backend,
        style=style,
        aspect=aspect or cell_aspect(frame[horizontal].nunique(), frame[vertical].nunique()),
        legend=bool(fill_by),
    )
    setup.style.palette.scale(scale)  # refuses a name that is not a scale before anything is drawn
    if from_background and (scale != "sequential" or fill_by):
        raise ValueError('from_background needs the "sequential" scale and no fill_by')
    names, fills = category_fills(frame, fill_by, colours, setup.style.palette)
    spec = HeatmapSpec(
        horizontal,
        vertical,
        value,
        first_seen(frame[horizontal]),
        first_seen(frame[vertical]),
        decimals,
        scale,
        centre,
        fill_by,
        names,
        fills,
        from_background,
    )
    return draw_matplotlib(setup, frame, spec) if setup.backend == "matplotlib" else draw_grammar(setup, frame, spec)


def category_fills(
    frame: pd.DataFrame, fill_by: str | None, colours: Mapping[str, str] | None, palette: Any
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """The categories that fill the tiles and the colour of each.

    Args:
        frame: The data.
        fill_by: Column naming the category of each tile, or ``None``.
        colours: The hex colour of each category by name, or ``None`` for the palette categories.
        palette: The palette whose categories are the default.

    Returns:
        The category names and their colours, in the order of ``colours`` when given; both empty without ``fill_by``.

    Raises:
        ValueError: If a category of the data has no colour.
    """
    if not fill_by:
        return (), ()
    seen = first_seen(frame[fill_by])
    if colours is None:
        return tuple(seen), tuple(palette.categories(len(seen)))
    missing = [name for name in seen if name not in colours]
    if missing:
        raise ValueError(f"colours has no colour for {missing}")
    names = [name for name in colours if name in seen]
    return tuple(names), tuple(colours[name] for name in names)


def scale_anchors(palette: Any, spec: HeatmapSpec) -> list[str]:
    """The anchor colours of the scale of a heatmap, lowest value first.

    Args:
        palette: The palette that names the scale.
        spec: What to draw.

    Returns:
        The palette anchors, with the first replaced by the background when ``spec.from_background`` is set.

    Examples:
        >>> from pweza.palette import OCEAN
        >>> spec = HeatmapSpec("a", "b", "c", [], [], 2, from_background=True)
        >>> scale_anchors(OCEAN, spec)[0] == OCEAN.background
        True
    """
    anchors = palette.scale(spec.scale)
    return [palette.background, *anchors[1:]] if spec.from_background else anchors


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


def scale_limits(values: pd.Series, scale: str, centre: float | None) -> tuple[float, float]:
    """The values at the two ends of the colour scale.

    A scale with a centre (diverging, or any scale given ``centre``) is symmetric about it, so that equal distances
    above and below read as equally strong; any other scale runs from the smallest to the largest value.

    Args:
        values: The tile values.
        scale: A colour scale name.
        centre: The value at the middle of the scale; ``None`` for 0 on a diverging scale and none otherwise.

    Returns:
        The lowest and highest value of the scale.

    Examples:
        >>> scale_limits(pd.Series([-1.0, 3.0]), "diverging", None)
        (-3.0, 3.0)
        >>> scale_limits(pd.Series([2.0, 6.0]), "sequential", None)
        (2.0, 6.0)
    """
    middle = 0.0 if centre is None and scale == "diverging" else centre
    if middle is None:
        return float(values.min()), float(values.max())
    reach = float((values - middle).abs().max()) or 1.0
    return middle - reach, middle + reach


def tile_colours(values: pd.Series, anchors: list[str], limits: tuple[float, float]) -> pd.Series:
    """The colour each value has on a scale, as the reader sees it on the tile.

    Args:
        values: The tile values.
        anchors: The anchor colours of the scale, lowest value first.
        limits: The values at the two ends of the scale.

    Returns:
        One colour per value, with the index of ``values``.

    Examples:
        >>> tile_colours(pd.Series([0.0, 1.0]), ["#000000", "#FFFFFF"], (0.0, 1.0)).tolist()
        ['#000000', '#FFFFFF']
    """
    low, high = limits
    spread = high - low
    return values.map(lambda number: sample(anchors, (number - low) / spread if spread > 0 else 0.0))


READABLE_CONTRAST = 4.5  # the contrast of a number with its tile that the WCAG asks of small text


def text_colours(tiles: pd.Series, ink: str, light: str) -> pd.Series:
    """The colour of the number on each tile: whichever of ``ink`` and ``light`` contrasts more with the tile.

    A tile of middle lightness may reach a contrast of 4.5 with neither, so the number is then drawn in black or white,
    whichever contrasts more, rather than in a brand colour that is hard to read.

    Args:
        tiles: The colour of each tile.
        ink: Colour for pale tiles.
        light: Colour for dark tiles.

    Returns:
        One colour per tile, with the index of ``tiles``.

    Examples:
        >>> text_colours(pd.Series(["#FFFFFF", "#000000"]), "#111111", "#FFFFFF").tolist()
        ['#111111', '#FFFFFF']
    """
    return tiles.map(lambda tile: readable_on(tile, ink, light))


def readable_on(tile: str, ink: str, light: str) -> str:
    """The colour of the number on one tile, falling back to black or white when neither brand colour is readable.

    Args:
        tile: The colour of the tile.
        ink: Colour for pale tiles.
        light: Colour for dark tiles.

    Returns:
        ``ink`` or ``light`` when it reaches a contrast of 4.5 with the tile, otherwise black or white.

    Examples:
        >>> readable_on("#808080", "#222222", "#FFFFFF")
        '#000000'
    """
    best = max((ink, light), key=lambda colour: contrast_ratio(colour, tile))
    if contrast_ratio(best, tile) >= READABLE_CONTRAST:
        return best
    return max(("#000000", "#FFFFFF"), key=lambda colour: contrast_ratio(colour, tile))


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
    fill = spec.groups or spec.value
    plot = plot + grammar.geom_tile(grammar.aes(fill=fill), color=palette.background, size=1.0)
    anchors = scale_anchors(palette, spec)
    limits = scale_limits(frame[spec.value], spec.scale, spec.centre)
    if spec.decimals is not None:
        tiles = (
            frame[spec.groups].astype(str).map(dict(zip(spec.names, spec.colours, strict=True)))
            if spec.groups
            else tile_colours(frame[spec.value], anchors, limits)
        )
        shown = frame.assign(
            label=frame[spec.value].map(lambda number: f"{number:.{spec.decimals}f}"),
            ink=text_colours(tiles, palette.ink, palette.background),
        )
        for colour, part in shown.groupby("ink"):
            plot = plot + grammar.geom_text(
                grammar.aes(label="label"), data=part, color=colour, size=grammar.text_size(setup.style.label_size)
            )
    if spec.groups:
        plot = plot + grammar.scale_fill_manual(
            values=list(spec.colours), limits=list(spec.names), labels=capitalised(list(spec.names))
        )
    else:
        plot = plot + grammar.scale_fill_gradientn(colors=anchors, limits=limits)
    plot = plot + grammar.scale_x_discrete(limits=spec.columns, labels=capitalised(spec.columns))
    plot = plot + grammar.scale_y_discrete(limits=spec.rows[::-1], labels=capitalised(spec.rows[::-1]))
    named = crowded(spec.columns, setup.width, setup.style.label_size)
    return grammar.finish(
        plot, setup.style, setup.titles, setup.width, setup.height, legend=bool(spec.groups), crowded=named
    )


def draw_matplotlib(setup: ChartSetup, frame: pd.DataFrame, spec: HeatmapSpec) -> Any:
    """Build the heatmap with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from matplotlib.colors import LinearSegmentedColormap, ListedColormap

    from pweza.engines import pyplot

    palette = setup.style.palette
    keyed = frame.assign(column_key=frame[spec.horizontal].astype(str), row_key=frame[spec.vertical].astype(str))
    grid = keyed.pivot(index="row_key", columns="column_key", values=spec.value).loc[spec.rows, spec.columns]  # noqa: PD010 - pivot, unlike pivot_table, rejects duplicate tiles
    anchors = scale_anchors(palette, spec)
    limits = scale_limits(frame[spec.value], spec.scale, spec.centre)
    fills = category_grid(keyed, spec)
    if fills is None:
        tiles = tile_colours(pd.Series(grid.to_numpy().ravel()), anchors, limits)
        colour_map = LinearSegmentedColormap.from_list("pweza", anchors)
        shown, low, high = grid.to_numpy(), limits[0], limits[1]
    else:
        tiles = pd.Series(np.array(spec.colours)[fills.ravel()])
        colour_map = ListedColormap(list(spec.colours))
        shown, low, high = fills, -0.5, len(spec.colours) - 0.5
    colours = text_colours(tiles, palette.ink, palette.background).to_numpy().reshape(grid.shape)
    with pyplot.styled_figure(setup.style, setup.width, setup.height, setup.panel) as (figure, axes):
        axes.imshow(shown, cmap=colour_map, vmin=low, vmax=high, aspect="auto")
        if spec.decimals is not None:
            for row, column in np.ndindex(grid.shape):
                text = f"{grid.to_numpy()[row, column]:.{spec.decimals}f}"
                axes.text(
                    column,
                    row,
                    text,
                    ha="center",
                    va="center",
                    color=colours[row, column],
                    fontsize=setup.style.label_size,
                )
        axes.set_xticks(range(len(spec.columns)), capitalised(spec.columns))
        axes.set_yticks(range(len(spec.rows)), capitalised(spec.rows))
        axes.spines[:].set_visible(False)
        axes.set_xticks(np.arange(len(spec.columns) + 1) - 0.5, minor=True)
        axes.set_yticks(np.arange(len(spec.rows) + 1) - 0.5, minor=True)
        axes.grid(which="minor", visible=True, color=palette.background, linewidth=2)
        axes.tick_params(which="minor", length=0)
        pyplot.apply_titles(axes, setup.titles, setup.style)
        if spec.groups:
            for colour, name in zip(spec.colours, capitalised(list(spec.names)), strict=True):
                axes.scatter([], [], marker="s", s=40, color=colour, label=name)
            pyplot.legend_below(axes, len(spec.names))
    return figure


def category_grid(keyed: pd.DataFrame, spec: HeatmapSpec) -> np.ndarray | None:
    """The category of every tile as an index into the category names, in the order of the rows and columns.

    Args:
        keyed: The data with ``column_key`` and ``row_key`` columns.
        spec: What to draw.

    Returns:
        A grid of integer codes, or ``None`` when tiles follow a colour scale.
    """
    if not spec.groups:
        return None
    codes = keyed[spec.groups].astype(str).map({name: index for index, name in enumerate(spec.names)})
    grid = keyed.assign(code=codes).pivot(index="row_key", columns="column_key", values="code")  # noqa: PD010 - rejects duplicate tiles
    return grid.loc[spec.rows, spec.columns].to_numpy().astype(int)
