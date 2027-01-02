"""The line chart: one or several series over an ordered axis, with an optional band and reference lines."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
import math
from typing import Any

import pandas as pd

from pweza.axes import (
    AxisLimits,
    calendar_ticks,
    format_ticks,
    horizontal_ticks,
    log_limits,
    nice_limits,
    resolve_ticks,
    tick_text,
    with_format,
    with_ticks,
)
from pweza.charts.annotations import (
    Annotations,
    annotations,
    draw_front_matplotlib,
    draw_levels_matplotlib,
    draw_rules_matplotlib,
    draw_spans_matplotlib,
    front_layers,
    level_layers,
    rule_layers,
    span_layers,
)
from pweza.charts.endlabels import EndLabel, EndLabelPlan, plan_end_labels
from pweza.charts.preparation import ChartSetup, capitalised, column_title, first_seen, legend_rows, prepare
from pweza.charts.steps import stepped
from pweza.engines.grammar import Grammar
from pweza.errors import UnsupportedFeatureError
from pweza.style import Style

MARKER_SIZE = 3.0  # diameter in points of a hollow observation marker
MARKER_EDGE = 0.5  # points


@dataclass(frozen=True, slots=True)
class LineSpec:
    """What a line chart draws.

    Attributes:
        horizontal: Horizontal axis column.
        vertical: Vertical axis column.
        by: Column naming the lines, or ``None`` for one line.
        lower: Lower edge column of the band, or ``None``.
        upper: Upper edge column of the band, or ``None``.
        names: The values of ``by`` in order of first appearance, the subject first; empty without ``by``.
        colours: One colour per name, or one colour without ``by``.
        dashed: Names drawn dashed.
        points: Names drawn as small hollow markers instead of a line.
        marks: The shaded spans, dotted reference lines, vertical rules and written notes.
        limits: Limits and ticks of the vertical axis.
        labels: Direct labels at the ends of the lines; empty for none.
        right: The horizontal position that leaves room for the labels, or ``None``.
        legend: Whether a legend row is drawn.
        ticks: Horizontal ticks, or empty for the engine's own.
        uniform: Whether every series is drawn at the same weight, with no subject.
        markers: Whether each line carries a small hollow marker at every point.
        log: Whether the vertical axis is logarithmic.
        tick_labels: The text of the horizontal ticks when a format was asked for, else empty.
    """

    horizontal: str
    vertical: str
    by: str | None
    lower: str | None
    upper: str | None
    names: list[str]
    colours: list[str]
    dashed: tuple[str, ...]
    points: tuple[str, ...]
    marks: Annotations
    limits: AxisLimits
    labels: tuple[EndLabel, ...] = ()
    right: Any = None
    legend: bool = True
    ticks: tuple[Any, ...] = ()
    uniform: bool = False
    markers: bool = False
    log: bool = False
    tick_labels: tuple[str, ...] = ()


def line(
    frame: pd.DataFrame,
    horizontal: str,
    vertical: str,
    *,
    by: str | None = None,
    subject: str | None = None,
    lower: str | None = None,
    upper: str | None = None,
    dashed: Sequence[str] = (),
    points: Sequence[str] = (),
    reference: float | Sequence[float] | None = None,
    spans: Sequence[tuple[float, float]] | None = None,
    notes: Sequence[tuple[float, float, str]] | None = None,
    rules: Sequence[tuple[float, str]] | None = None,
    from_zero: bool = False,
    unit_interval: bool = False,
    label_ends: bool = False,
    xticks: Sequence[float] | str | None = None,
    yticks: Sequence[float] | None = None,
    xformat: str | None = None,
    yformat: str | None = None,
    limits: AxisLimits | None = None,
    uniform: bool = False,
    markers: bool = False,
    step: str | None = None,
    log: bool = False,
    legend: bool = True,
    colours: Sequence[str] | None = None,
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
    """Draw ``vertical`` against ``horizontal`` as a line, one line per value of ``by``, with an optional band.

    The standard rules are applied: one subject line at the heavy weight in the subject colour, other series at the
    light weight, a second series of the same role dashed, observations as small hollow markers, a dotted
    reference line, round limits with about four ticks, and a plot area of about 2:1.

    Args:
        frame: The data, one row per point, in plotting order.
        horizontal: Column of the horizontal axis, numeric or datetime.
        vertical: Column of the vertical axis.
        by: Column whose values name the lines; at most four.
        subject: The value of ``by`` that is the subject; the first value when omitted.
        lower: Column of the lower edge of the band; needs ``upper``.
        upper: Column of the upper edge of the band; needs ``lower``.
        dashed: Values of ``by`` drawn dashed, for a second series of the subject's colour.
        points: Values of ``by`` drawn as small hollow markers, for observations.
        reference: Height or heights of dotted reference lines, such as a nominal level or zero.
        spans: Horizontal ranges to shade behind the data, each ``(start, end)``, for a window or regime such as a peak.
        notes: Text written on the plot in ink with a halo, each ``(x, y, text)`` at data positions.
        rules: Dotted vertical lines, each ``(x, label)`` with the label at the top, for a choice or a change.
        from_zero: Start the vertical axis at 0, for an error or a width.
        unit_interval: Fix the vertical axis to 0 to 1, for a rate.
        label_ends: Name each line at its last point, in ink that reads on the background with a white halo, and leave
            room for the names on the right. Needs ``by``.
        xticks: Horizontal tick positions, such as ``range(0, 25, 6)``, ``"hours"`` for 0, 6, 12, 18 and 24, or
            ``"months"``, ``"quarters"`` or ``"years"`` for a column of dates;
            whole-number data gets whole-number ticks by default.
        yticks: Vertical tick positions; the axis widens to hold them. Round ticks from the data when omitted.
        xformat: Text of the horizontal ticks: ``"percent"``, ``"thousands"``, ``"compact"`` or a format string; a
            ``strftime`` format such as ``"%b %Y"`` for dates.
        yformat: Text of the vertical ticks, in the same formats; ``"percent"`` reads values as shares (0.25 is 25 %).
        limits: Limits and ticks of the vertical axis from :func:`pweza.shared_limits`, so that several figures share
            one scale; computed from the data when omitted.
        uniform: Draw every series at the same light weight, with no subject, for many lines that carry one meaning,
            such as the quantile levels of a day.
        markers: Put a small hollow marker of the line's colour at every point, for a few points such as quantile slots.
        step: Draw a staircase, for a distribution function: ``"post"`` holds each value forward to the next position,
            ``"pre"`` holds it back from its own. A band follows the steps. Not with ``markers`` or ``points``.
        log: Draw the vertical axis on a logarithmic scale with a tick at every power of ten, for a quantity that
            spans decades such as a tail probability; every value and reference line must be above zero.
        legend: Draw the one-row legend under the axis; pass ``False`` when ``label_ends`` names the lines.
        colours: Hex colours in order of first appearance; the palette categories, subject first, when omitted.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None``.
        source: Where the data come from, written under the plot after ``Source:``, or ``None``.
        xlabel: The horizontal axis title; the capitalised column name by default, ``""`` to hide it.
        ylabel: The vertical axis title; the capitalised column name by default, ``""`` to hide it.
        size: A size name (``"column"``, ``"half"``, ``"slide"``, ``"phone"``) or a text-width share.
        aspect: Width over height of the plotting area; the style's aspect for this chart when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure: a lets-plot plot, a plotnine ``ggplot`` or a matplotlib ``Figure``.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        UnsupportedFeatureError: If only one of ``lower`` and ``upper`` is given, a name is not a value of ``by``,
            ``label_ends`` lacks ``by`` or has ``log`` or a text axis, ``step`` has ``markers`` or ``points``, or
            ``log`` has ``from_zero`` or ``unit_interval``.
        UnknownChoiceError: If ``step`` is not ``"post"`` or ``"pre"``, or the size, style or engine is not valid.
        ValueError: If ``log`` is set and a value is not above zero.
    """
    check_options(
        {"band": (lower, upper), "by": by, "label_ends": label_ends, "step": step, "log": log},
        {"markers": markers, "points": points, "from_zero": from_zero, "unit_interval": unit_interval},
    )
    setup = prepare(
        frame,
        {"horizontal": horizontal, "vertical": vertical, "by": by, "lower": lower, "upper": upper},
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel=ylabel,
        default_horizontal=column_title(horizontal),
        default_vertical=column_title(vertical),
        size=size,
        backend=backend,
        style=style,
        aspect=aspect,
        kind="line",
        legend=bool(by) and legend,
    )
    frame = stepped(frame, horizontal, by=by, where=step) if step else frame
    names = ordered_names(first_seen(frame[by]) if by else [], subject)
    check_named(names, by, subject, dashed, points)
    chosen = list(colours) if colours else list(setup.style.palette.categories(max(len(names), 1)))
    marks = annotations(spans, reference, notes, rules)
    limits = limits or value_limits(frame, (vertical, lower, upper), marks, (log, from_zero, unit_interval))
    limits = with_format(with_ticks(limits, yticks), yformat)
    plan = (
        plan_end_labels(setup, frame, horizontal, vertical, str(by), names, chosen, limits)
        if label_ends and by
        else None
    )
    spec = make_spec(
        (horizontal, vertical, by, lower, upper),
        (names, chosen, tuple(dashed), tuple(points)),
        (marks, limits, plan),
        (axis_ticks(xticks, plan, frame[horizontal], xformat), bool(by) and legend),
        (uniform, markers, log),
    )
    return draw_matplotlib(setup, frame, spec) if setup.backend == "matplotlib" else draw_grammar(setup, frame, spec)


def make_spec(
    columns: tuple[str, str, str | None, str | None, str | None],
    series: tuple[list[str], list[str], tuple[str, ...], tuple[str, ...]],
    drawn: tuple[Annotations, AxisLimits, EndLabelPlan | None],
    axis: tuple[tuple[tuple[Any, ...], tuple[str, ...]], bool],
    flags: tuple[bool, bool, bool],
) -> LineSpec:
    """Put the choices of a line chart into its specification.

    Args:
        columns: The horizontal, vertical, grouping, lower and upper columns.
        series: The names, their colours, the dashed names and the names drawn as points.
        drawn: The annotations, the limits of the vertical axis and the plan of the end labels, which may be ``None``.
        axis: The horizontal ticks with their text, and whether a legend row is drawn.
        flags: Whether the lines are uniform, carry markers and sit on a logarithmic axis.

    Returns:
        The specification.
    """
    (horizontal, vertical, by, lower, upper), (names, colours, dashed, points) = columns, series
    marks, limits, plan = drawn
    (ticks, tick_labels), legend = axis
    uniform, markers, log = flags
    return LineSpec(
        horizontal, vertical, by, lower, upper, names, colours, dashed, points, marks,
        plan.limits if plan else limits,
        plan.labels if plan else (),
        plan.right if plan else None,
        legend, ticks, uniform, markers, log, tick_labels,
    )  # fmt: skip


def check_options(chosen: dict[str, Any], others: dict[str, Any]) -> None:
    """Refuse the combinations of options that have no meaning.

    Args:
        chosen: ``band`` (the lower and upper columns), ``by``, ``label_ends``, ``step`` and ``log``.
        others: ``markers``, ``points``, ``from_zero`` and ``unit_interval``.

    Raises:
        UnsupportedFeatureError: For a band with one edge, end labels without ``by`` or on a logarithmic axis, a
            staircase with markers, or a logarithmic axis with a fixed start.
    """
    lower, upper = chosen["band"]
    if (lower is None) != (upper is None):
        raise UnsupportedFeatureError("a band needs both lower and upper")
    if chosen["label_ends"] and not chosen["by"]:
        raise UnsupportedFeatureError("label_ends names the lines of a chart with a grouping column; give by")
    if chosen["label_ends"] and chosen["log"]:
        raise UnsupportedFeatureError("label_ends is not available on a logarithmic axis")
    if chosen["step"] and (others["markers"] or others["points"]):
        raise UnsupportedFeatureError("a staircase has no markers: drop step, or markers and points")
    if chosen["log"] and (others["from_zero"] or others["unit_interval"]):
        raise UnsupportedFeatureError("a logarithmic axis has no zero: drop from_zero and unit_interval")


def value_limits(
    frame: pd.DataFrame, columns: tuple[str, str | None, str | None], marks: Annotations, scale: tuple[bool, bool, bool]
) -> AxisLimits:
    """Limits and ticks of the vertical axis from the data and the marked levels.

    Args:
        frame: The data.
        columns: The value column and the lower and upper edge columns of the band, which may be ``None``.
        marks: The annotations, whose reference lines and notes must fit too.
        scale: Whether the axis is logarithmic, starts at 0, and is fixed to 0 to 1.

    Returns:
        The limits and the ticks.
    """
    value, lower, upper = columns
    log, from_zero, unit_interval = scale
    heights = [frame[value]] + ([frame[lower], frame[upper]] if lower and upper else [])
    levels = list(marks.levels) + [note.y for note in marks.notes]
    if log:
        return log_limits(*heights, levels)
    return nice_limits(*heights, levels, from_zero=from_zero, unit_interval=unit_interval)


def check_named(
    names: list[str], by: str | None, subject: str | None, dashed: Sequence[str], points: Sequence[str]
) -> None:
    """Check that every line that is singled out is a value of the grouping column.

    Args:
        names: The values of the grouping column.
        by: Name of the grouping column.
        subject: The line drawn heavy, or ``None``.
        dashed: The lines drawn dashed.
        points: The lines drawn with points.

    Raises:
        UnsupportedFeatureError: If a named line is not one of the values.

    Examples:
        >>> check_named(["a", "b"], "group", "a", ["b"], [])
    """
    for group, listed in (("subject", [subject] if subject else []), ("dashed", dashed), ("points", points)):
        unknown = [name for name in listed if name not in names]
        if unknown:
            raise UnsupportedFeatureError(f"{group} {unknown} are not values of {by!r}: {names}")


def axis_ticks(
    ticks: Sequence[float] | str | None, plan: EndLabelPlan | None, column: pd.Series, how: str | None = None
) -> tuple[tuple[Any, ...], tuple[str, ...]]:
    """The ticks of the horizontal axis with their text: those asked for, those the end labels need, or whole numbers.

    Args:
        ticks: The ``xticks`` argument of the chart.
        plan: The plan of the end labels, or ``None``.
        column: The horizontal column.
        how: The ``xformat`` argument of the chart, or ``None``.

    Returns:
        The ticks, empty for the engine's own, and their text, empty when no format was asked for.
    """
    if pd.api.types.is_datetime64_any_dtype(column) and (isinstance(ticks, str) or (how and "%" in how) or not plan):
        return calendar_ticks(column, ticks if isinstance(ticks, str) else None, how)
    resolved = resolve_ticks(ticks)
    chosen = resolved if resolved is not None else (plan.ticks if plan else numeric_ticks(column))
    if how and not chosen and pd.api.types.is_numeric_dtype(column):
        chosen = horizontal_ticks(column)
    return chosen, format_ticks(chosen, how) if how else ()


def numeric_ticks(column: pd.Series) -> tuple[float, ...]:
    """Whole-number ticks for a column of whole numbers, and none (the engine's own) for anything else.

    Args:
        column: The horizontal column.

    Returns:
        The ticks, or an empty tuple.
    """
    if (
        pd.api.types.is_numeric_dtype(column)
        and len(column)
        and column.notna().all()
        and (column == column.round()).all()
    ):
        return horizontal_ticks(column)
    return ()


def ordered_names(names: list[str], subject: str | None) -> list[str]:
    """The names with the subject moved to the front, so that it takes the first colour.

    Args:
        names: The values of the grouping column in order of first appearance.
        subject: The subject's name, or ``None`` to keep the order.

    Returns:
        The names, subject first.

    Examples:
        >>> ordered_names(["a", "b", "c"], "b")
        ['b', 'a', 'c']
    """
    if subject is None or subject not in names:
        return names
    return [subject, *[name for name in names if name != subject]]


def as_text(part: pd.DataFrame, column: str) -> pd.DataFrame:
    """The rows with a column converted to text, so that the legend keys match the names.

    Args:
        part: Some rows of the data.
        column: The grouping column.

    Returns:
        A copy with the column as text.
    """
    return part.assign(**{column: part[column].astype(str)})


def draw_grammar(setup: ChartSetup, frame: pd.DataFrame, spec: LineSpec) -> Any:
    """Build the line chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    style = setup.style
    plot = grammar.ggplot()
    for layer in span_layers(grammar, style, spec.marks, spec.limits.bottom, spec.limits.top):
        plot = plot + layer
    if spec.lower:
        edges = {"x": spec.horizontal, "ymin": spec.lower, "ymax": spec.upper}
        if spec.by:
            edges["group"] = spec.by
        band = grammar.geom_ribbon(
            grammar.aes(**edges),
            data=frame.dropna(subset=[spec.lower, spec.upper]),
            fill=style.palette.band,
            alpha=0.8,
            size=0,
        )
        plot = plot + band
    for layer in level_layers(grammar, style, spec.marks) + rule_layers(grammar, style, spec.marks):
        plot = plot + layer
    if spec.by:
        for component in series_layers(grammar, setup, frame, spec):
            plot = plot + component
    else:
        plot = plot + grammar.geom_line(
            grammar.aes(x=spec.horizontal, y=spec.vertical),
            data=frame,
            color=spec.colours[0],
            size=grammar.line_size(style.subject_width),
        )
    for layer in front_layers(grammar, style, spec.marks, spec.limits):
        plot = plot + layer
    plot = plot + grammar.value_axis(spec.limits, log=spec.log)
    if spec.labels:
        for component in end_label_layers(grammar, setup, frame, spec):
            plot = plot + component
    if spec.ticks:
        dated = isinstance(spec.ticks[0], datetime)
        scale = grammar.scale_x_datetime if dated else grammar.scale_x_continuous
        plot = plot + scale(breaks=list(spec.ticks), labels=list(spec.tick_labels) or tick_text(spec.ticks))
    return grammar.finish(plot, style, setup.titles, setup.width, setup.height, legend=spec.legend)


def end_label_layers(grammar: Grammar, setup: ChartSetup, frame: pd.DataFrame, spec: LineSpec) -> list[Any]:
    """The text layers of the direct labels, and an invisible point that leaves room for them on the right.

    Args:
        grammar: The engine adapter.
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        Layers to add to a plot, one after another.
    """
    style = setup.style
    room = frame.iloc[:1].assign(**{spec.horizontal: spec.right, spec.vertical: spec.limits.bottom})
    layers = [grammar.geom_blank(grammar.aes(x=spec.horizontal, y=spec.vertical), data=room)]
    for colour in dict.fromkeys(label.colour for label in spec.labels):
        shown = pd.DataFrame(
            [
                {spec.horizontal: label.x, spec.vertical: label.y, "text": label.text}
                for label in spec.labels
                if label.colour == colour
            ]
        )
        layers.append(
            grammar.end_label(
                grammar.aes(x=spec.horizontal, y=spec.vertical, label="text"),
                shown,
                colour,
                style.label_size,
                style.font,
                style.palette.background,
            )
        )
    return layers


def series_layers(grammar: Grammar, setup: ChartSetup, frame: pd.DataFrame, spec: LineSpec) -> list[Any]:
    """The layers and scales of the lines and markers of a chart with a grouping column.

    Colour, line type and line size are mapped to the same column with one set of limits and labels, so that the
    engine draws a single legend whose keys show the colour, the dash and the weight of each series.

    Args:
        grammar: The engine adapter.
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        Layers and scales to add to a plot, one after another.
    """
    style = setup.style
    labels = capitalised(spec.names)
    widths = [
        grammar.line_size(style.subject_width if index == 0 and not spec.uniform else style.second_width)
        for index in range(len(spec.names))
    ]
    patterns = [
        grammar.no_line if name in spec.points else "dashed" if name in spec.dashed else "solid" for name in spec.names
    ]
    by = str(spec.by)
    marked = frame[by].astype(str).isin(spec.points)
    mapping = {"x": spec.horizontal, "y": spec.vertical, "color": by, "linetype": by, "size": by}
    components = [
        grammar.geom_line(grammar.aes(**mapping), data=as_text(frame[~marked.to_numpy()], by)),
        grammar.scale_color_manual(values=spec.colours, limits=spec.names, labels=labels),
        grammar.scale_linetype_manual(values=patterns, limits=spec.names, labels=labels),
        grammar.scale_size_manual(values=widths, limits=spec.names, labels=labels),
    ]
    rows = legend_rows(labels, setup.width)
    if rows > 1 and not marked.any():
        components.append(grammar.guides(color=grammar.guide_legend(nrow=rows)))
    if marked.any():
        shapes = [grammar.hollow_circle if name in spec.points else grammar.no_shape for name in spec.names]
        # lets-plot cannot hide the line stub of a marker key, so the key gets a hairline and a small marker
        key_size = grammar.line_size(style.context_width * 2) if grammar.pixels else grammar.marker_size(MARKER_SIZE)
        sizes = [key_size if name in spec.points else width for name, width in zip(spec.names, widths, strict=True)]
        components.append(
            grammar.guides(color=grammar.guide_legend(nrow=rows, override_aes={"shape": shapes, "size": sizes}))
        )
    if spec.markers:
        components.append(
            grammar.geom_point(
                grammar.aes(x=spec.horizontal, y=spec.vertical, color=by),
                data=as_text(frame[~marked.to_numpy()], by),
                shape=grammar.hollow_circle,
                fill=style.palette.background,
                size=grammar.marker_size(MARKER_SIZE),
                stroke=MARKER_EDGE,
            )
        )
    if marked.any():
        components.append(
            grammar.geom_point(
                grammar.aes(x=spec.horizontal, y=spec.vertical, color=by),
                data=as_text(frame[marked.to_numpy()], by),
                shape=grammar.hollow_circle,
                fill=style.palette.background,
                size=grammar.marker_size(MARKER_SIZE),
                stroke=MARKER_EDGE,
            )
        )
    return components


def draw_matplotlib(setup: ChartSetup, frame: pd.DataFrame, spec: LineSpec) -> Any:
    """Build the line chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from pweza.engines import pyplot

    style = setup.style
    with pyplot.styled_figure(style, setup.width, setup.height, setup.panel) as (figure, axes):
        draw_spans_matplotlib(axes, style, spec.marks)
        groups = (
            [(name, frame[frame[spec.by].astype(str) == name]) for name in spec.names] if spec.by else [("", frame)]
        )
        for index, ((name, part), colour) in enumerate(zip(groups, spec.colours, strict=False)):
            if spec.lower and spec.upper and part[spec.lower].notna().any():
                axes.fill_between(
                    part[spec.horizontal],
                    part[spec.lower],
                    part[spec.upper],
                    color=style.palette.band,
                    alpha=0.8,
                    linewidth=0,
                )
            label = capitalised([name])[0] if name else None
            if name in spec.points:
                axes.plot(
                    part[spec.horizontal],
                    part[spec.vertical],
                    linestyle="none",
                    marker="o",
                    markersize=MARKER_SIZE,
                    markerfacecolor=style.palette.background,
                    markeredgecolor=colour,
                    markeredgewidth=MARKER_EDGE,
                    label=label,
                    zorder=3,
                )
                continue
            axes.plot(
                part[spec.horizontal],
                part[spec.vertical],
                color=colour,
                linewidth=style.subject_width if index == 0 and not spec.uniform else style.second_width,
                linestyle="--" if name in spec.dashed else "-",
                solid_capstyle="round",
                marker="o" if spec.markers else None,
                markersize=MARKER_SIZE,
                markerfacecolor=style.palette.background,
                markeredgecolor=colour,
                markeredgewidth=MARKER_EDGE,
                label=label,
                zorder=2,
            )
        draw_levels_matplotlib(axes, style, spec.marks)
        draw_rules_matplotlib(axes, style, spec.marks)
        draw_front_matplotlib(axes, style, spec.marks, spec.limits)
        if spec.log:
            axes.set_yscale("log")
        axes.set_ylim(spec.limits.bottom, spec.limits.top)
        pyplot.set_value_ticks(axes, spec.limits)
        if spec.log:
            axes.minorticks_off()
        if spec.ticks:
            axes.set_xticks(list(spec.ticks), list(spec.tick_labels) or None)
        if spec.labels:
            pyplot.end_labels(axes, spec.labels, spec.right, style)
        pyplot.apply_titles(axes, setup.titles, style)
        if spec.by and spec.legend:
            rows = legend_rows(capitalised(spec.names), setup.width)
            pyplot.legend_below(axes, math.ceil(len(spec.names) / rows))
    return figure
