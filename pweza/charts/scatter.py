"""The scatter chart: one hollow marker for each row, optionally grouped, with a highlighted subset and a diagonal."""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from pweza.axes import AxisLimits, nice_limits
from pweza.charts.ellipses import covariance_ellipse
from pweza.charts.preparation import ChartSetup, check_columns, column_title, first_seen, group_colours, prepare
from pweza.engines.grammar import Grammar
from pweza.errors import UnsupportedFeatureError
from pweza.style import Style

MARKER_POINTS = 3.4  # the diameter in points of a marker
CURVE_POINTS = 360  # points along the limit circle
LABEL_START = -0.3  # where the name starts, as a share of the radius from the vertical axis
LABEL_OUTSET = 1.13  # how far above the circle the name sits, as a multiple of its height there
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
        limit: Radius of the limit circle about the origin, or ``None``.
        limit_label: The name written on the limit.
        ellipse: The share of each group inside its covariance ellipse, or ``None`` for no ellipse.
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
    limit: float | None = None
    limit_label: str = ""
    ellipse: float | None = None


def scatter(
    frame: pd.DataFrame,
    x: str,
    y: str,
    *,
    by: str | None = None,
    highlight: str | None = None,
    identity: bool = False,
    limit: float | None = None,
    limit_label: str = "Limit",
    ellipse: float | None = None,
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
        limit: Radius of a dashed limit circle about the origin, such as the rating of a transformer when the axes are
            active and reactive power. The points beyond it are drawn in the highlight colour and the share beyond it
            is written on the limit. A circle needs equal scales, so the plotting area is square.
        limit_label: The name written on the limit, followed by the share of points beyond it.
        ellipse: The share of each group to hold inside a covariance ellipse, such as 0.95, drawn as an outline in the
            colour of the group; ``None`` draws none. The ellipse shows the spread and the correlation of a cloud, and
            a group with fewer than three points or with points on a line has none.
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
        UnsupportedFeatureError: If ``limit`` is given together with ``highlight``.
        ValueError: If the frame has no row with both values present, ``limit`` is not positive or ``ellipse`` is not
            between 0 and 1.
    """
    check_columns(frame, {"x": x, "y": y, "by": by, "highlight": highlight})
    kept = frame.dropna(subset=[x, y])
    if kept.empty:
        raise ValueError("a scatter chart needs at least one row with both values present")
    if limit is not None:
        if limit <= 0:
            raise ValueError(f"limit must be positive, got {limit}")
        if highlight is not None:
            raise UnsupportedFeatureError("a limit marks the points beyond it, so it cannot be combined with highlight")
        beyond = np.hypot(kept[x].to_numpy(dtype=float), kept[y].to_numpy(dtype=float)) > limit
        kept = kept.assign(beyond_limit=beyond)
        highlight = "beyond_limit"
        limit_label = f"{limit_label}: {beyond.mean():.1%} beyond"
    if ellipse is not None and not 0.0 < ellipse < 1.0:
        raise ValueError(f"ellipse must lie between 0 and 1, got {ellipse}")
    equal = identity or limit is not None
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
        aspect=1.0 if equal else None,
    )
    names = first_seen(kept[by]) if by else [""]
    chosen = list(colours) if colours else group_colours(setup.style.palette, len(names), highlight is not None)
    if equal:
        shared = nice_limits(
            kept[x].to_numpy(dtype=float), kept[y].to_numpy(dtype=float), [0.0] if limit is None else [0.0, limit]
        )
        horizontal = vertical = shared
    else:
        horizontal, vertical = cloud_limits(kept, x, y, by, ellipse)
    spec = ScatterSpec(x, y, by, highlight, identity, names, chosen, horizontal, vertical, limit, limit_label, ellipse)
    draw = draw_matplotlib if setup.backend == "matplotlib" else draw_grammar
    return draw(setup, kept, spec)


def cloud_limits(
    frame: pd.DataFrame, x: str, y: str, by: str | None, ellipse: float | None
) -> tuple[AxisLimits, AxisLimits]:
    """The axis limits of a cloud, wide enough to hold the covariance ellipses when they are drawn.

    Args:
        frame: The rows to draw.
        x: Column of the horizontal values.
        y: Column of the vertical values.
        by: Column naming the groups, or ``None``.
        ellipse: The share inside each ellipse, or ``None`` for no ellipses.

    Returns:
        The horizontal and the vertical limits.
    """
    horizontal = [frame[x].to_numpy(dtype=float)]
    vertical = [frame[y].to_numpy(dtype=float)]
    if ellipse is not None:
        for _, points in frame.groupby(by, sort=False) if by else [(None, frame)]:
            outline = covariance_ellipse(points[x].to_numpy(dtype=float), points[y].to_numpy(dtype=float), ellipse)
            horizontal.append(outline["x"].to_numpy())
            vertical.append(outline["y"].to_numpy())
    return nice_limits(np.concatenate(horizontal)), nice_limits(np.concatenate(vertical))


def group_ellipse(points: pd.DataFrame, spec: ScatterSpec) -> pd.DataFrame:
    """The covariance ellipse of one group, empty when no ellipse is asked for.

    Args:
        points: The rows of one group.
        spec: What to draw.

    Returns:
        A frame with ``x`` and ``y`` along the outline.
    """
    if spec.ellipse is None:
        return pd.DataFrame({"x": [], "y": []})
    return covariance_ellipse(points[spec.x].to_numpy(dtype=float), points[spec.y].to_numpy(dtype=float), spec.ellipse)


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
    """Where each group's name is written, clear of the cloud.

    Args:
        frame: The data.
        spec: What to draw.

    Returns:
        One row for each named group, with ``x``, ``y``, ``text``, its colour index and the
        ``align`` of the text. A group with an ellipse is named at the right end of the
        outline, and one without at its highest marker.
    """
    lift = LABEL_LIFT * (spec.vertical.top - spec.vertical.bottom)
    rows = []
    for index, (points, name) in enumerate(zip(groups(frame, spec), spec.names, strict=True)):
        if not name:
            continue
        text = name[:1].upper() + name[1:]
        outline = group_ellipse(points, spec)
        if len(outline):
            far = outline.loc[outline["x"].idxmax()]
            rows.append((float(far["x"]) + lift / 2, float(far["y"]) + lift, text, index, "left"))
        else:
            top = points.loc[points[spec.y].idxmax()]
            rows.append((float(top[spec.x]), float(points[spec.y].max()) + lift, text, index, "right"))
    return pd.DataFrame(rows, columns=["x", "y", "text", "index", "align"])


def limit_curve(spec: ScatterSpec, radius: float) -> pd.DataFrame:
    """The points of the limit circle that lie inside the axes, in runs so that a gap is not joined.

    Args:
        spec: What to draw, for its axis limits.
        radius: The radius of the limit circle.

    Returns:
        A frame with ``x``, ``y`` and ``piece``, the number of the unbroken run a point belongs to.
    """
    angle = np.linspace(0.0, 2.0 * np.pi, CURVE_POINTS)
    x_values, y_values = radius * np.cos(angle), radius * np.sin(angle)
    inside = (
        (x_values >= spec.horizontal.bottom)
        & (x_values <= spec.horizontal.top)
        & (y_values >= spec.vertical.bottom)
        & (y_values <= spec.vertical.top)
    )
    piece = np.cumsum(np.r_[True, inside[1:] != inside[:-1]])
    curve = pd.DataFrame({"x": x_values, "y": y_values, "piece": piece})[inside]
    return curve.reset_index(drop=True)


def limit_name(spec: ScatterSpec, radius: float) -> pd.DataFrame:
    """Where the limit is named: just above the top of the circle, or at its first visible point if not.

    Args:
        spec: What to draw, for its axis limits and the text.
        radius: The radius of the limit circle.

    Returns:
        One row with ``x``, ``y`` and ``text``.
    """
    x_value = LABEL_START * radius
    y_value = np.sqrt(radius**2 - x_value**2) * LABEL_OUTSET
    fits = (
        spec.horizontal.bottom <= x_value <= spec.horizontal.top
        and spec.vertical.bottom <= y_value <= spec.vertical.top
    )
    if not fits:
        first = limit_curve(spec, radius).iloc[0]
        x_value, y_value = float(first["x"]), float(first["y"])
    return pd.DataFrame({"x": [x_value], "y": [y_value], "text": [spec.limit_label]})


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
    if spec.limit is not None:
        for _, curve in limit_curve(spec, spec.limit).groupby("piece"):
            plot = plot + grammar.geom_path(
                grammar.aes(x="x", y="y"),
                data=curve,
                color=palette.ink,
                linetype="dashed",
                size=grammar.line_size(style.context_width * 1.4),
            )
        plot = plot + grammar.end_label(
            grammar.aes(x="x", y="y", label="text"),
            limit_name(spec, spec.limit),
            palette.ink,
            style.label_size,
            style.font,
            palette.background,
            align="left",
        )
    for points, colour in zip(groups(frame, spec), spec.colours, strict=True):
        outline = group_ellipse(points, spec)
        if len(outline):
            plot = plot + grammar.geom_path(
                grammar.aes(x="x", y="y"),
                data=outline,
                color=colour,
                size=grammar.line_size(style.context_width * 1.4),
            )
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
                align=str(row["align"].iloc[0]),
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
        if spec.limit is not None:
            for _, curve in limit_curve(spec, spec.limit).groupby("piece"):
                axes.plot(
                    curve["x"],
                    curve["y"],
                    color=palette.ink,
                    linestyle="--",
                    linewidth=style.context_width * 1.4,
                )
            name = limit_name(spec, spec.limit).iloc[0]
            axes.text(
                name["x"],
                name["y"],
                name["text"],
                ha="left",
                va="bottom",
                fontsize=style.label_size,
                color=palette.ink,
                path_effects=[withStroke(linewidth=2.5, foreground=palette.background)],
            )
        for points, colour in zip(groups(frame, spec), spec.colours, strict=True):
            outline = group_ellipse(points, spec)
            if len(outline):
                axes.plot(outline["x"], outline["y"], color=colour, linewidth=style.context_width * 1.4)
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
                ha=row["align"],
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
