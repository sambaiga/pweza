"""The scatter chart: one hollow marker for each row, optionally grouped, with a highlighted subset and a diagonal."""

from dataclasses import dataclass
from typing import Any

import pandas as pd

from pweza.axes import AxisLimits, nice_limits
from pweza.charts.preparation import ChartSetup, check_columns, column_title, first_seen, group_colours, prepare
from pweza.engines.grammar import Grammar
from pweza.style import Style

MARKER_POINTS = 3.4  # the diameter in points of a marker
LABEL_LIFT = 0.05  # how far a group's name sits above its centre, as a share of the vertical range


@dataclass(frozen=True, slots=True)
class ScatterSpec:
    """What a scatter chart draws.

    Attributes:
        x: Column of the horizontal values.
        y: Column of the vertical values.
        by: Column naming the groups, or ``None`` for one group.
        highlight: Column of booleans marking the points to notice, or ``None``.
        identity: Whether the diagonal ``y = x`` is drawn.
        names: The group names in order of first appearance.
        colours: The colour of each group.
        horizontal: Limits of the horizontal axis.
        vertical: Limits of the vertical axis.
    """

    x: str
    y: str
    by: str | None
    highlight: str | None
    identity: bool
    names: list[str]
    colours: list[str]
    horizontal: AxisLimits
    vertical: AxisLimits


def scatter(
    frame: pd.DataFrame,
    x: str,
    y: str,
    *,
    by: str | None = None,
    highlight: str | None = None,
    identity: bool = False,
    colours: list[str] | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str | None = None,
    ylabel: str | None = None,
    size: str | float = "column",
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw one hollow marker for each row, grouped by colour, with the points to notice in the highlight colour.

    A group is named once, on its own markers, so the chart has no legend. ``identity=True`` draws the dotted diagonal
    on which the two columns agree and gives both axes the same limits, so the plotting area is square and a point's
    distance from the diagonal is its error. The highlight column marks the rows to notice, such as seasons without an
    onset, in the highlight colour and filled.

    Args:
        frame: One row for each marker.
        x: Column of the horizontal values.
        y: Column of the vertical values.
        by: Column naming the groups; one group when omitted.
        highlight: Column of booleans; the rows that are true are drawn in the highlight colour.
        identity: Whether to draw the diagonal and use the same limits on both axes.
        colours: Hex colours in order of first appearance; the palette categories when omitted.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; the column name when omitted.
        ylabel: The vertical axis title; the column name when omitted.
        size: A size name or a fraction of the text width.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        ValueError: If the frame has no row with both values present.
    """
    check_columns(frame, {"x": x, "y": y, "by": by, "highlight": highlight})
    kept = frame.dropna(subset=[x, y])
    if kept.empty:
        raise ValueError("a scatter chart needs at least one row with both values present")
    setup = prepare(
        kept,
        {"x": x, "y": y, "by": by, "highlight": highlight},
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
        aspect=1.0 if identity else None,
    )
    names = first_seen(kept[by]) if by else [""]
    chosen = list(colours) if colours else group_colours(setup.style.palette, len(names), highlight is not None)
    if identity:
        shared = nice_limits(kept[x].to_numpy(dtype=float), kept[y].to_numpy(dtype=float))
        horizontal = vertical = shared
    else:
        horizontal = nice_limits(kept[x].to_numpy(dtype=float))
        vertical = nice_limits(kept[y].to_numpy(dtype=float))
    spec = ScatterSpec(x, y, by, highlight, identity, names, chosen, horizontal, vertical)
    draw = draw_matplotlib if setup.backend == "matplotlib" else draw_grammar
    return draw(setup, kept, spec)


def groups(frame: pd.DataFrame, spec: ScatterSpec) -> list[pd.DataFrame]:
    """The rows of each group, in the order of ``spec.names``.

    Args:
        frame: The data.
        spec: What to draw.

    Returns:
        One frame for each group.
    """
    if spec.by is None:
        return [frame]
    keyed = frame[spec.by].astype(str)
    return [frame[keyed == name] for name in spec.names]


def centres(frame: pd.DataFrame, spec: ScatterSpec) -> pd.DataFrame:
    """Where each group's name is written: ending just above its highest marker, so it lies clear of the cloud.

    Args:
        frame: The data.
        spec: What to draw.

    Returns:
        One row for each named group, with ``x``, ``y``, ``text`` and its colour index.
    """
    lift = LABEL_LIFT * (spec.vertical.top - spec.vertical.bottom)
    rows = [
        (
            float(points.loc[points[spec.y].idxmax(), spec.x]),
            float(points[spec.y].max()) + lift,
            name[:1].upper() + name[1:],
            index,
        )
        for index, (points, name) in enumerate(zip(groups(frame, spec), spec.names, strict=True))
        if name
    ]
    return pd.DataFrame(rows, columns=["x", "y", "text", "index"])


def marked(points: pd.DataFrame, spec: ScatterSpec) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split a group's rows into the ordinary ones and the highlighted ones.

    Args:
        points: The rows of one group.
        spec: What to draw.

    Returns:
        The ordinary rows and the highlighted rows.
    """
    if spec.highlight is None:
        return points, points.iloc[0:0]
    flag = points[spec.highlight].astype(bool)
    return points[~flag], points[flag]


def draw_grammar(setup: ChartSetup, frame: pd.DataFrame, spec: ScatterSpec) -> Any:
    """Build the scatter chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    style = setup.style
    palette = style.palette
    plot = grammar.ggplot()
    if spec.identity:
        diagonal = pd.DataFrame(
            {
                "x": [spec.horizontal.bottom],
                "y": [spec.horizontal.bottom],
                "xend": [spec.horizontal.top],
                "yend": [spec.horizontal.top],
            }
        )
        plot = plot + grammar.geom_segment(
            grammar.aes(x="x", xend="xend", y="y", yend="yend"),
            data=diagonal,
            color=palette.grey_dark,
            linetype="dotted",
            size=grammar.line_size(style.context_width * 1.2),
        )
    for points, colour in zip(groups(frame, spec), spec.colours, strict=True):
        ordinary, flagged = marked(points, spec)
        for part, edge, fill in (
            (ordinary, colour, palette.background),
            (flagged, palette.highlight, palette.highlight),
        ):
            if len(part):
                plot = plot + grammar.geom_point(
                    grammar.aes(x=spec.x, y=spec.y),
                    data=part,
                    color=edge,
                    fill=fill,
                    shape=grammar.hollow_circle,
                    size=grammar.marker_size(MARKER_POINTS),
                )
    names = centres(frame, spec)
    for index, colour in enumerate(spec.colours):
        row = names[names["index"] == index]
        if len(row):
            plot = plot + grammar.end_label(
                grammar.aes(x="x", y="y", label="text"),
                row,
                palette.readable(colour),
                style.label_size,
                style.font,
                palette.background,
                align="right",
            )
    plot = plot + grammar.scale_x_continuous(
        limits=(spec.horizontal.bottom, spec.horizontal.top), breaks=list(spec.horizontal.ticks)
    )
    plot = plot + grammar.value_axis(spec.vertical)
    return grammar.finish(plot, style, setup.titles, setup.width, setup.height, legend=False)


def draw_matplotlib(setup: ChartSetup, frame: pd.DataFrame, spec: ScatterSpec) -> Any:
    """Build the scatter chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from matplotlib.patheffects import withStroke

    from pweza.engines import pyplot

    style = setup.style
    palette = style.palette
    with pyplot.styled_figure(style, setup.width, setup.height, setup.panel) as (figure, axes):
        if spec.identity:
            axes.plot(
                [spec.horizontal.bottom, spec.horizontal.top],
                [spec.horizontal.bottom, spec.horizontal.top],
                color=palette.grey_dark,
                linestyle=":",
                linewidth=style.context_width * 1.2,
            )
        for points, colour in zip(groups(frame, spec), spec.colours, strict=True):
            ordinary, flagged = marked(points, spec)
            for part, edge, fill in (
                (ordinary, colour, palette.background),
                (flagged, palette.highlight, palette.highlight),
            ):
                axes.scatter(
                    part[spec.x],
                    part[spec.y],
                    s=MARKER_POINTS**2,
                    facecolors=fill,
                    edgecolors=edge,
                    linewidths=style.context_width,
                    zorder=3,
                )
        names = centres(frame, spec)
        for _, row in names.iterrows():
            axes.text(
                row["x"],
                row["y"],
                row["text"],
                ha="right",
                va="bottom",
                fontsize=style.label_size,
                color=palette.readable(spec.colours[int(row["index"])]),
                path_effects=[withStroke(linewidth=2.5, foreground=palette.background)],
            )
        axes.set_xlim(spec.horizontal.bottom, spec.horizontal.top)
        axes.set_ylim(spec.vertical.bottom, spec.vertical.top)
        axes.set_xticks(list(spec.horizontal.ticks))
        axes.set_yticks(list(spec.vertical.ticks))
        pyplot.apply_titles(axes, setup.titles, style)
    return figure
