"""Layout of a chain of stations: one flow moves from left to right and another, each with a quantity, moves back.

A pure function that returns a ``Layout`` of inch positions; nothing here draws.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from pweza.diagrams.arrange import MARGIN, TITLE_SPACE
from pweza.diagrams.components import Badge, Label, Layout, Link, Rule, Shape
from pweza.diagrams.layout import check_words_fit, wrap_text
from pweza.diagrams.procedures import CAPTION_LINE, CAPTION_POINTS, TITLE_POINTS

MINIMUM_STATIONS = 2
MAXIMUM_STATIONS = 6
BADGE_RADIUS = 0.17
NAME_ROW = 0.3  # height of the row of station names
GROUND_ROW = 0.2  # height of the ground line above the names
GOODS_ROW = 0.42  # height of the icons and goods arrows above the ground line
ORDERS_ROW = 1.5  # height of the centre of the order arrows above the names
HEADING_BASE = 1.72  # height where the quantity headings start
HEADING_LINES = 3
DOT = 0.1
GROUND_WIDTH = 5.0  # points
ARROW_INSET = 0.08


@dataclass(frozen=True, slots=True)
class Station:
    """One station of a chain.

    Attributes:
        name: Name of the station, written under its icon.
        icon: Name of a Bootstrap icon.
        quantity: The quantity that the station places or receives, written over its dot; empty for none.
        unit: The unit of that quantity, under its name.
    """

    name: str
    icon: str
    quantity: str = ""
    unit: str = ""


def chain_layout(
    stations: Sequence[Station],
    *,
    width: float,
    goods: str = "goods",
    orders: str = "orders",
    lead: str = "",
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Lay stations out on a ground line, with goods arrows forward and order arrows back over quantity headings.

    Args:
        stations: The stations from the source of the goods to the customer, two to six.
        width: Width of the diagram, inches.
        goods: Name of the flow from left to right.
        orders: Name of the flow from right to left, written on its first arrow.
        lead: Word written under each goods arrow, for example ``"lead time"``; none when empty.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout.

    Raises:
        ValueError: If the number of stations is not between two and six, or a name or quantity does not fit.

    Examples:
        >>> stations = [Station("Factory", "building-gear", "Orders of the factory", "units"), Station("Shop", "shop")]
        >>> layout = chain_layout(stations, width=5.0)
        >>> len(layout.badges), len(layout.links)
        (2, 1)
    """
    count = len(stations)
    if not MINIMUM_STATIONS <= count <= MAXIMUM_STATIONS:
        raise ValueError(f"a chain shows between {MINIMUM_STATIONS} and {MAXIMUM_STATIONS} stations, got {count}")
    slot = (width - 2 * MARGIN) / count
    check_words_fit([station.name for station in stations], slot, CAPTION_POINTS, "station")
    check_words_fit([station.quantity for station in stations], slot * 0.9, TITLE_POINTS, "quantity")
    header = TITLE_SPACE if title else 0.0
    headings = any(station.quantity for station in stations)
    height = MARGIN + (HEADING_BASE + HEADING_LINES * CAPTION_LINE if headings else ORDERS_ROW + 0.3) + header
    centres = [MARGIN + (index + 0.5) * slot for index in range(count)]
    ground_y = NAME_ROW + GROUND_ROW
    goods_y = ground_y + GOODS_ROW
    labels: list[Label] = []
    badges: list[Badge] = []
    links: list[Link] = []
    rules: list[Rule] = [Rule((MARGIN, ground_y), (width - MARGIN, ground_y), False, "grey", GROUND_WIDTH)]
    shapes: list[Shape] = []
    for index, (station, centre) in enumerate(zip(stations, centres, strict=True)):
        badges.append(Badge((centre, goods_y), station.icon, "subject", False))
        labels.append(Label((centre, NAME_ROW), station.name, "ink", -3.0, True, "center", "center"))
        if index < count - 1:
            left, right = centre + BADGE_RADIUS + ARROW_INSET, centres[index + 1] - BADGE_RADIUS - ARROW_INSET
            links.append(Link(((left, goods_y), (right, goods_y)), goods if index == 0 else None))
            if lead:
                labels.append(
                    Label(((left + right) / 2, goods_y - 0.17), lead, "muted", -3.0, False, "center", "center")
                )
        if station.quantity:
            shapes.append(Shape("ellipse", (centre - DOT / 2, ORDERS_ROW - DOT / 2, DOT, DOT), "subject", 0.0, False))
            rules.append(Rule((centre, ORDERS_ROW + DOT / 2), (centre, HEADING_BASE - 0.04), True, "subject", 0.8))
            text = wrap_text(station.quantity, slot * 0.9, TITLE_POINTS)
            lift = CAPTION_LINE * 1.2 if station.unit else 0.0
            labels.append(Label((centre, HEADING_BASE + lift), text, "subject", -2.0, True, "center", "bottom"))
            if station.unit:
                labels.append(Label((centre, HEADING_BASE), station.unit, "muted", -3.0, False, "center", "bottom"))
        if index < count - 1 and station.quantity and stations[index + 1].quantity:
            links.append(
                Link(
                    ((centres[index + 1] - DOT, ORDERS_ROW), (centre + DOT, ORDERS_ROW)),
                    orders if index == count - 2 else None,
                )
            )
    return Layout(
        (),
        tuple(links),
        width,
        round(height, 6),
        title,
        subtitle,
        labels=tuple(labels),
        badges=tuple(badges),
        rules=tuple(rules),
        shapes=tuple(shapes),
    )
