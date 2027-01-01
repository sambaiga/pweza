"""Layout of a chain of sites: goods move from left to right and orders, each a demand to forecast, move back.

A pure function that returns a ``Layout`` of inch positions; nothing here draws.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from pweza.diagrams.arrange import MARGIN, TITLE_SPACE
from pweza.diagrams.components import Badge, Label, Layout, Link, Rule, Shape
from pweza.diagrams.layout import check_words_fit, wrap_text
from pweza.diagrams.procedures import CAPTION_LINE, CAPTION_POINTS, TITLE_POINTS

MINIMUM_SITES = 2
MAXIMUM_SITES = 6
BADGE_RADIUS = 0.17
NAME_ROW = 0.3  # height of the row of site names
GROUND_ROW = 0.2  # height of the ground line above the names
GOODS_ROW = 0.42  # height of the icons and goods arrows above the ground line
ORDERS_ROW = 1.5  # height of the centre of the order arrows above the names
HEADING_BASE = 1.72  # height where the demand headings start
HEADING_LINES = 3
DOT = 0.1
GROUND_WIDTH = 5.0  # points
ARROW_INSET = 0.08


@dataclass(frozen=True, slots=True)
class Site:
    """One site of a chain.

    Attributes:
        name: Name of the site, written under its icon.
        icon: Name of a Bootstrap icon.
        demand: The demand that the site places or receives, written over its dot; empty for none.
        unit: The unit of that demand, under its name.
    """

    name: str
    icon: str
    demand: str = ""
    unit: str = ""


def chain_layout(
    sites: Sequence[Site],
    *,
    width: float,
    goods: str = "goods",
    orders: str = "orders",
    lead: str = "",
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Lay sites out on a ground line, with goods arrows forward and order arrows back over demand headings.

    Args:
        sites: The sites from the source of the goods to the customer, two to six.
        width: Width of the diagram, inches.
        goods: Name of the flow from left to right.
        orders: Name of the flow from right to left, written on its first arrow.
        lead: Word written under each goods arrow, for example ``"lead time"``; none when empty.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout.

    Raises:
        ValueError: If the number of sites is not between two and six, or a name or demand does not fit.

    Examples:
        >>> sites = [Site("Factory", "building-gear", "Orders of the factory", "units"), Site("Shop", "shop")]
        >>> layout = chain_layout(sites, width=5.0)
        >>> len(layout.badges), len(layout.links)
        (2, 1)
    """
    count = len(sites)
    if not MINIMUM_SITES <= count <= MAXIMUM_SITES:
        raise ValueError(f"a chain shows between {MINIMUM_SITES} and {MAXIMUM_SITES} sites, got {count}")
    slot = (width - 2 * MARGIN) / count
    check_words_fit([site.name for site in sites], slot, CAPTION_POINTS, "site")
    check_words_fit([site.demand for site in sites], slot * 0.9, TITLE_POINTS, "demand")
    header = TITLE_SPACE if title else 0.0
    headings = any(site.demand for site in sites)
    height = MARGIN + (HEADING_BASE + HEADING_LINES * CAPTION_LINE if headings else ORDERS_ROW + 0.3) + header
    centres = [MARGIN + (index + 0.5) * slot for index in range(count)]
    ground_y = NAME_ROW + GROUND_ROW
    goods_y = ground_y + GOODS_ROW
    labels: list[Label] = []
    badges: list[Badge] = []
    links: list[Link] = []
    rules: list[Rule] = [Rule((MARGIN, ground_y), (width - MARGIN, ground_y), False, "grey", GROUND_WIDTH)]
    shapes: list[Shape] = []
    for index, (site, centre) in enumerate(zip(sites, centres, strict=True)):
        badges.append(Badge((centre, goods_y), site.icon, "subject", False))
        labels.append(Label((centre, NAME_ROW), site.name, "ink", -3.0, True, "center", "center"))
        if index < count - 1:
            left, right = centre + BADGE_RADIUS + ARROW_INSET, centres[index + 1] - BADGE_RADIUS - ARROW_INSET
            links.append(Link(((left, goods_y), (right, goods_y)), goods if index == 0 else None))
            if lead:
                labels.append(
                    Label(((left + right) / 2, goods_y - 0.17), lead, "muted", -3.0, False, "center", "center")
                )
        if site.demand:
            shapes.append(Shape("ellipse", (centre - DOT / 2, ORDERS_ROW - DOT / 2, DOT, DOT), "subject", 0.0, False))
            rules.append(Rule((centre, ORDERS_ROW + DOT / 2), (centre, HEADING_BASE - 0.04), True, "subject", 0.8))
            text = wrap_text(site.demand, slot * 0.9, TITLE_POINTS)
            lift = CAPTION_LINE * 1.2 if site.unit else 0.0
            labels.append(Label((centre, HEADING_BASE + lift), text, "subject", -2.0, True, "center", "bottom"))
            if site.unit:
                labels.append(Label((centre, HEADING_BASE), site.unit, "muted", -3.0, False, "center", "bottom"))
        if index < count - 1 and site.demand and sites[index + 1].demand:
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
