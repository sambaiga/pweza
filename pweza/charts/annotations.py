"""What a chart adds to the data: shaded spans behind it, dotted reference lines, and written notes on the plot."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import pandas as pd

from pweza.axes import AxisLimits
from pweza.engines.grammar import Grammar
from pweza.style import Style

SPAN_WASH = 0.88  # how pale the shading of a span is, as a share of the background
REFERENCE_PATTERN = "dotted"
RULE_LABEL_DROP = 0.06  # how far below the top of the plot a rule's label is written, as a share of the height


@dataclass(frozen=True, slots=True)
class Note:
    """A piece of text written on the plot at a data position.

    Attributes:
        x: Horizontal position of the start of the text.
        y: Vertical position of the text.
        text: The text.
    """

    x: float
    y: float
    text: str


@dataclass(frozen=True, slots=True)
class Rule:
    """A dotted vertical line at a position on the horizontal axis, with a short label at its top.

    Attributes:
        x: Position of the line.
        text: The label, centred on the line at the top of the plot; none when empty.
    """

    x: float
    text: str = ""


@dataclass(frozen=True, slots=True)
class Annotations:
    """The spans, reference levels, vertical rules and notes of one chart.

    Attributes:
        spans: Horizontal ranges to shade behind the data, as ``(start, end)``.
        levels: Heights of dotted reference lines.
        notes: Text written on the plot.
        rules: Dotted vertical lines with their labels.
    """

    spans: tuple[tuple[float, float], ...] = ()
    levels: tuple[float, ...] = ()
    notes: tuple[Note, ...] = ()
    rules: tuple[Rule, ...] = ()


def annotations(
    spans: Sequence[tuple[float, float]] | None = None,
    reference: float | Sequence[float] | None = None,
    notes: Sequence[tuple[float, float, str]] | None = None,
    rules: Sequence[tuple[float, str]] | None = None,
) -> Annotations:
    """Gather the arguments of a chart into annotations, checking each.

    Args:
        spans: Horizontal ranges to shade, each ``(start, end)`` with ``start`` below ``end``.
        reference: Height or heights of dotted reference lines.
        notes: Text to write on the plot, each ``(x, y, text)``.
        rules: Dotted vertical lines, each ``(x, label)``; the label may be empty.

    Returns:
        The annotations.

    Raises:
        ValueError: If a span ends before it starts.

    Examples:
        >>> annotations(spans=[(6, 9)], reference=0, notes=[(1, 2, "peak")]).levels
        (0.0,)
        >>> annotations(rules=[(4, "Chosen")]).rules
        (Rule(x=4.0, text='Chosen'),)
    """
    ranges = tuple((float(start), float(end)) for start, end in spans or ())
    reversed_ranges = [pair for pair in ranges if pair[0] >= pair[1]]
    if reversed_ranges:
        raise ValueError(f"a span must start before it ends, got {reversed_ranges}")
    levels = (
        ()
        if reference is None
        else (float(reference),)
        if isinstance(reference, int | float)
        else tuple(map(float, reference))
    )
    written = tuple(Note(float(x), float(y), str(text)) for x, y, text in notes or ())
    return Annotations(ranges, levels, written, tuple(Rule(float(x), str(text)) for x, text in rules or ()))


def span_layers(grammar: Grammar, style: Style, shown: Annotations, bottom: float, top: float) -> list[Any]:
    """The shaded spans, to draw before everything else so that they sit behind the data.

    Args:
        grammar: The engine adapter.
        style: The style to draw.
        shown: The annotations.
        bottom: The lower limit of the vertical axis, where a span starts.
        top: The upper limit of the vertical axis, where a span ends.

    Returns:
        Layers to add to a plot; none without spans.
    """
    if not shown.spans:
        return []
    palette = style.palette
    ranges = pd.DataFrame(
        {
            "start": [pair[0] for pair in shown.spans],
            "end": [pair[1] for pair in shown.spans],
            "low": bottom,
            "high": top,
        }
    )
    return [
        grammar.geom_rect(
            grammar.aes(xmin="start", xmax="end", ymin="low", ymax="high"),
            data=ranges,
            fill=palette.wash(palette.highlight, SPAN_WASH),
            alpha=1.0,
            size=0,
        )
    ]


def level_layers(grammar: Grammar, style: Style, shown: Annotations) -> list[Any]:
    """The dotted reference lines.

    Args:
        grammar: The engine adapter.
        style: The style to draw.
        shown: The annotations.

    Returns:
        Layers to add to a plot, one for each level.
    """
    return [
        grammar.geom_hline(
            yintercept=level,
            color=style.palette.grey_dark,
            linetype=REFERENCE_PATTERN,
            size=grammar.line_size(style.context_width),
        )
        for level in shown.levels
    ]


def rule_layers(grammar: Grammar, style: Style, shown: Annotations) -> list[Any]:
    """The dotted vertical rules.

    Args:
        grammar: The engine adapter.
        style: The style to draw.
        shown: The annotations.

    Returns:
        Layers to add to a plot, one for each rule.
    """
    return [
        grammar.geom_vline(
            xintercept=rule.x,
            color=style.palette.grey_dark,
            linetype=REFERENCE_PATTERN,
            size=grammar.line_size(style.context_width),
        )
        for rule in shown.rules
    ]


def rule_label_height(limits: AxisLimits) -> float:
    """The height at which the label of a vertical rule is written, just below the top of the plot.

    Args:
        limits: The limits of the vertical axis.

    Returns:
        The height, in data units.

    Examples:
        >>> from pweza.axes import AxisLimits
        >>> rule_label_height(AxisLimits(0.0, 10.0, (0.0, 5.0, 10.0)))
        9.4
    """
    return limits.top - RULE_LABEL_DROP * (limits.top - limits.bottom)


def front_layers(grammar: Grammar, style: Style, shown: Annotations, limits: AxisLimits) -> list[Any]:
    """The layers drawn over the data: the notes and the labels of the rules, in ink with a halo of the background.

    Args:
        grammar: The engine adapter.
        style: The style to draw.
        shown: The annotations.
        limits: The limits of the vertical axis, below whose top the labels of the rules are written.

    Returns:
        Layers to add to a plot, in order.
    """
    layers: list[Any] = []
    if shown.notes:
        frame = pd.DataFrame([{"x": note.x, "y": note.y, "text": note.text} for note in shown.notes])
        layers.append(
            grammar.end_label(
                grammar.aes(x="x", y="y", label="text"),
                frame,
                style.palette.ink,
                style.note_size,
                style.font,
                style.palette.background,
            )
        )
    labelled = [rule for rule in shown.rules if rule.text]
    if labelled:
        frame = pd.DataFrame([{"x": rule.x, "y": rule_label_height(limits), "text": rule.text} for rule in labelled])
        layers.append(
            grammar.end_label(
                grammar.aes(x="x", y="y", label="text"),
                frame,
                style.palette.ink,
                style.note_size,
                style.font,
                style.palette.background,
                align="centre",
            )
        )
    return layers


def draw_spans_matplotlib(axes: Any, style: Style, shown: Annotations) -> None:
    """Shade the spans on matplotlib axes, behind the data.

    Args:
        axes: The axes to draw on; a span covers the full height.
        style: The style to draw.
        shown: The annotations.
    """
    palette = style.palette
    for start, end in shown.spans:
        axes.axvspan(start, end, color=palette.wash(palette.highlight, SPAN_WASH), linewidth=0, zorder=0)


def draw_levels_matplotlib(axes: Any, style: Style, shown: Annotations) -> None:
    """Draw the dotted reference lines on matplotlib axes.

    Args:
        axes: The axes to draw on.
        style: The style to draw.
        shown: The annotations.
    """
    for level in shown.levels:
        axes.axhline(level, color=style.palette.grey_dark, linestyle=":", linewidth=style.context_width, zorder=1)


def draw_rules_matplotlib(axes: Any, style: Style, shown: Annotations) -> None:
    """Draw the dotted vertical rules on matplotlib axes.

    Args:
        axes: The axes to draw on.
        style: The style to draw.
        shown: The annotations.
    """
    for rule in shown.rules:
        axes.axvline(rule.x, color=style.palette.grey_dark, linestyle=":", linewidth=style.context_width, zorder=1)


def draw_front_matplotlib(axes: Any, style: Style, shown: Annotations, limits: AxisLimits) -> None:
    """Write the notes and the labels of the rules on matplotlib axes, over the data, in ink with a halo.

    Args:
        axes: The axes to draw on.
        style: The style to draw.
        shown: The annotations.
        limits: The limits of the vertical axis, below whose top the labels of the rules are written.
    """
    from matplotlib.patheffects import withStroke

    for note in shown.notes:
        axes.text(
            note.x,
            note.y,
            note.text,
            ha="left",
            va="center",
            fontsize=style.note_size,
            color=style.palette.ink,
            path_effects=[withStroke(linewidth=2.5, foreground=style.palette.background)],
            zorder=6,
        )
    for rule in shown.rules:
        if rule.text:
            axes.text(
                rule.x,
                rule_label_height(limits),
                rule.text,
                ha="center",
                va="center",
                fontsize=style.note_size,
                color=style.palette.ink,
                path_effects=[withStroke(linewidth=2.5, foreground=style.palette.background)],
                zorder=6,
            )
