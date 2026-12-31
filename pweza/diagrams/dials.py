"""Layout of a dial: a scale with a limit, a needle at a value and an optional marked range.

A pure function that returns a ``Layout`` of inch positions; nothing here draws.
"""

import math

from pweza.diagrams.components import Label, Layout, Rule, Shape

RING_SHARE = 0.18  # width of the scale's ring as a share of the radius
LOW_TINT = 0.55
HIGH_TINT = 0.55
BAND_TINT = 0.75
NEEDLE_WIDTH = 2.0
LIMIT_WIDTH = 1.6
HUB_SIZE = 0.1
HEADER_ROW = 0.55
MARGIN = 0.08
LABEL_ROOM = 0.32


def gauge_layout(
    value: float,
    *,
    limit: float,
    span: tuple[float, float],
    width: float = 1.8,
    band: tuple[float, float] | None = None,
    label: str = "",
    role: str = "subject",
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Lay a half-circle dial out: a grey scale up to a limit, the range beyond it marked, and a needle.

    Args:
        value: The reading the needle points at; it is held to the span.
        limit: The value where the scale changes, for example a regulatory limit; it must lie inside the span.
        span: The lowest and highest values of the scale.
        width: Width of the diagram, inches.
        band: A range inside the scale to mark in a pale tint of the needle's colour, or ``None``.
        label: Text under the dial, for example the reading with its unit.
        role: Colour role of the needle and the band.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout.

    Raises:
        ValueError: If the span is empty, or the limit or band lies outside it.

    Examples:
        >>> layout = gauge_layout(1.06, limit=1.10, span=(1.0, 1.14), label="1.06 per unit")
        >>> len(layout.shapes), len(layout.rules)
        (3, 2)
    """
    low, high = span
    if not low < high:
        raise ValueError(f"the span {span} must run from a low to a higher value")
    if not low <= limit <= high:
        raise ValueError(f"the limit {limit} lies outside the span {span}")
    if band is not None and not low <= band[0] < band[1] <= high:
        raise ValueError(f"the band {band} lies outside the span {span}")

    def angle(reading: float) -> float:
        """Degrees anticlockwise from the right for a reading: the low end is at the left.

        Args:
            reading: A value on the scale.

        Returns:
            The angle in degrees, 180 at the low end and 0 at the high end.
        """
        return 180.0 - 180.0 * (reading - low) / (high - low)

    radius = width / 2 - MARGIN
    header = HEADER_ROW if title else 0.0
    label_room = LABEL_ROOM if label else 0.0
    height = radius + MARGIN * 2 + label_room + header
    centre = (width / 2, MARGIN + label_room)
    box = (centre[0] - radius, centre[1] - radius, 2 * radius, 2 * radius)
    ring = RING_SHARE * radius
    shapes = [
        Shape("wedge", box, "muted", LOW_TINT, False, angle(limit), 180.0, ring),
        Shape("wedge", box, "highlight", HIGH_TINT, False, 0.0, angle(limit), ring),
    ]
    if band is not None:
        inner = radius - 1.4 * ring
        inner_box = (centre[0] - inner, centre[1] - inner, 2 * inner, 2 * inner)
        shapes.append(
            Shape("wedge", inner_box, role, BAND_TINT, False, angle(band[1]), angle(band[0]), inner - ring * 0.4)
        )
    hub = (centre[0] - HUB_SIZE / 2, centre[1] - HUB_SIZE / 2, HUB_SIZE, HUB_SIZE)
    shapes.append(Shape("ellipse", hub, role, 0.0, False, raised=True))
    limit_angle = math.radians(angle(limit))
    reading = math.radians(angle(min(max(value, low), high)))
    rules = [
        Rule(
            (
                centre[0] + (radius - ring * 1.3) * math.cos(limit_angle),
                centre[1] + (radius - ring * 1.3) * math.sin(limit_angle),
            ),
            (
                centre[0] + (radius + ring * 0.3) * math.cos(limit_angle),
                centre[1] + (radius + ring * 0.3) * math.sin(limit_angle),
            ),
            False,
            "highlight",
            LIMIT_WIDTH,
        ),
        Rule(
            centre,
            (centre[0] + (radius - ring) * math.cos(reading), centre[1] + (radius - ring) * math.sin(reading)),
            False,
            role,
            NEEDLE_WIDTH,
        ),
    ]
    labels = (
        [Label((centre[0], MARGIN + label_room / 2), label, "ink", -2.0, True, "center", "center")] if label else []
    )
    return Layout(
        (), (), width, round(height, 6), title, subtitle, labels=tuple(labels), rules=tuple(rules), shapes=tuple(shapes)
    )
