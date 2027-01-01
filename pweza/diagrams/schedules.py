"""Layout of a timeline: bars for work that runs over periods, and milestones under them.

A pure function that returns a ``Layout`` of inch positions; nothing here draws.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from pweza.diagrams.components import Card, Label, Layout, Rule, Shape
from pweza.diagrams.layout import wrap_text
from pweza.diagrams.procedures import CAPTION_POINTS

LABEL_COLUMN = 0.27  # share of the width for the bars' labels
ROW_PITCH = 0.3
BAR_HEIGHT = 0.16
TAIL_HEIGHT = 0.08
TAIL_TINT = 0.6
BAND_ROW = 0.3
MILESTONE_SIZE = 0.13
MILESTONE_TIER = 0.4
MILESTONE_LABEL_WIDTH = 1.5
HEADER_ROW = 0.55
RIGHT_MARGIN = 0.1


@dataclass(frozen=True, slots=True)
class Bar:
    """Work that runs over some periods.

    Attributes:
        label: Name of the work, at the left of its bar.
        start: Start, in periods from the beginning (0-based, may be fractional).
        end: End, in the same units.
        tail: ``(start, end)`` of a lighter continuation at lower intensity, or ``None``.
    """

    label: str
    start: float
    end: float
    tail: tuple[float, float] | None = None


@dataclass(frozen=True, slots=True)
class Milestone:
    """A point in time at which evidence exists that did not before.

    Attributes:
        position: Time, in periods from the beginning.
        label: What exists, one to three short lines.
    """

    position: float
    label: str


def milestone_marks(
    milestones: Sequence[Milestone], *, left: float, unit: float, line: float, width: float
) -> tuple[list[Shape], list[Label]]:
    """The dots and the labels of the milestones on their line, alternating the labels over two tiers.

    Args:
        milestones: The milestones.
        left: Left edge of the time axis, inches.
        unit: Width of one period, inches.
        line: Height of the milestone line, inches.
        width: Width of the diagram, inches.

    Returns:
        The dots and the labels.

    Examples:
        >>> dots, notes = milestone_marks([Milestone(1.0, "Done")], left=1.0, unit=0.5, line=0.5, width=4.0)
        >>> len(dots), len(notes)
        (1, 1)
    """
    shapes: list[Shape] = []
    labels: list[Label] = []
    for index, milestone in enumerate(sorted(milestones, key=lambda item: item.position)):
        centre = left + milestone.position * unit
        shapes.append(
            Shape(
                "ellipse",
                (centre - MILESTONE_SIZE / 2, line - MILESTONE_SIZE / 2, MILESTONE_SIZE, MILESTONE_SIZE),
                "highlight",
                0.0,
                False,
            )
        )
        text = wrap_text(milestone.label, MILESTONE_LABEL_WIDTH, CAPTION_POINTS)
        at_edge = centre + MILESTONE_LABEL_WIDTH / 2 > width
        anchor, align = (width - 0.02, "right") if at_edge else (centre, "center")
        labels.append(
            Label((anchor, line - 0.14 - (index % 2) * MILESTONE_TIER), text, "highlight", -3.0, False, align, "top")
        )
    return shapes, labels


def timeline_layout(
    bars: Sequence[Bar],
    milestones: Sequence[Milestone] = (),
    *,
    width: float,
    spans: int = 4,
    per_span: int = 4,
    span_name: str = "Year",
    milestones_name: str = "Evidence",
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Lay bars out one under another on a shared time axis, with milestones on a line below them.

    Spans (for example years) are shaded in turn so that the periods (for example quarters) can be read without
    gridlines. Milestones are below the bars, not on them, because a mark on a bar reads as belonging to that bar.

    Args:
        bars: The bars, from the top.
        milestones: The milestones, in any order; labels alternate between two tiers.
        width: Width of the diagram, inches.
        spans: Number of spans, for example years.
        per_span: Periods in each span, for example 4 quarters.
        span_name: Word before each span's number in the heading.
        milestones_name: Name of the milestone line.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout.

    Raises:
        ValueError: If a bar or milestone lies outside the time axis, or a bar ends before it starts.

    Examples:
        >>> layout = timeline_layout([Bar("Build", 0, 3)], [Milestone(3.0, "Done")], width=6.0)
        >>> len(layout.shapes)
        2
    """
    periods = spans * per_span
    for bar in bars:
        pieces = [(bar.start, bar.end), *([bar.tail] if bar.tail else [])]
        for start, end in pieces:
            if not 0 <= start < end <= periods:
                raise ValueError(f"bar {bar.label!r} runs from {start} to {end}, outside 0 to {periods}")
    for milestone in milestones:
        if not 0 <= milestone.position <= periods:
            raise ValueError(f"milestone {milestone.label!r} is at {milestone.position}, outside 0 to {periods}")
    left = LABEL_COLUMN * width
    unit = (width - left - RIGHT_MARGIN) / periods
    rows = len(bars)
    milestone_room = (BAND_ROW + MILESTONE_TIER + 0.45) if milestones else 0.0
    header = HEADER_ROW if title else 0.0
    height = header + BAND_ROW + rows * ROW_PITCH + milestone_room + 0.1
    top = height - header
    bars_bottom = top - BAND_ROW - rows * ROW_PITCH
    cards: list[Card] = []
    labels: list[Label] = []
    shapes: list[Shape] = []
    rules: list[Rule] = []
    for span in range(spans):
        if span % 2 == 0:
            cards.append(
                Card(
                    (left + span * per_span * unit, bars_bottom, per_span * unit, BAND_ROW + rows * ROW_PITCH), "muted"
                )
            )
        labels.append(
            Label(
                (left + (span + 0.5) * per_span * unit, top - BAND_ROW / 2),
                f"{span_name} {span + 1}",
                "muted",
                -2.0,
                True,
                "center",
                "center",
            )
        )
    for index, bar in enumerate(bars):
        middle = top - BAND_ROW - (index + 0.5) * ROW_PITCH
        labels.append(
            Label(
                (left - 0.1, middle),
                wrap_text(bar.label, left - 0.15, CAPTION_POINTS),
                "ink",
                -3.0,
                False,
                "right",
                "center",
            )
        )
        if bar.tail:
            shapes.append(
                Shape(
                    "bar",
                    (
                        left + bar.tail[0] * unit,
                        middle - TAIL_HEIGHT / 2,
                        (bar.tail[1] - bar.tail[0]) * unit,
                        TAIL_HEIGHT,
                    ),
                    "subject",
                    TAIL_TINT,
                    False,
                )
            )
        role = "highlight" if index == 0 else "subject"
        shapes.append(
            Shape(
                "bar",
                (left + bar.start * unit, middle - BAR_HEIGHT / 2, (bar.end - bar.start) * unit, BAR_HEIGHT),
                role,
                0.0,
                False,
            )
        )
    if milestones:
        line = bars_bottom - BAND_ROW / 2
        rules.append(Rule((left, line), (left + periods * unit, line)))
        labels.append(Label((left - 0.1, line), milestones_name, "muted", -2.0, True, "right", "center"))
        marks, notes = milestone_marks(milestones, left=left, unit=unit, line=line, width=width)
        shapes.extend(marks)
        labels.extend(notes)
    return Layout(
        (),
        (),
        width,
        round(height, 6),
        title,
        subtitle,
        cards=tuple(cards),
        labels=tuple(labels),
        rules=tuple(rules),
        shapes=tuple(shapes),
    )
