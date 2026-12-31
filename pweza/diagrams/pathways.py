"""Layout of lanes: each lane routes from a present practice to a changed one, and names who takes it.

A pure function that returns a ``Layout`` of inch positions; nothing here draws.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from pweza.diagrams.components import Badge, Block, Card, Label, Layout, Link, Rule, Shape
from pweza.diagrams.layout import check_words_fit, wrap_text
from pweza.diagrams.procedures import CAPTION_LINE, CAPTION_POINTS, TITLE_POINTS

MAXIMUM_LANES = 6
TITLE_COLUMN = 0.19  # share of the width for the badge and the lane's title
BEFORE_START = 0.21
BEFORE_WIDTH = 0.28
AFTER_START = 0.54
AFTER_WIDTH = 0.27
ACTOR_START = 0.83
ACTOR_WIDTH = 0.15
LANE_GAP = 0.12
LANE_PADDING = 0.2
LANE_FLOOR = 0.7
HEADING_ROW = 0.35
HEADER_ROW = 0.55
STRIP_PADDING = 0.14
BULLET = 0.07
ACCENT_WIDTH = 2.5  # points


@dataclass(frozen=True, slots=True)
class Lane:
    """One route from a present practice to a changed one.

    Attributes:
        title: Name of the lane, wrapped beside its badge.
        icon: Name of a Bootstrap icon.
        before: What happens today.
        after: What the work changes it to.
        actor: Who takes the decision.
        role: Colour role of the lane's accent, badge and actor box.
    """

    title: str
    icon: str
    before: str
    after: str
    actor: str
    role: str = "subject"


def lanes_layout(
    lanes: Sequence[Lane],
    *,
    width: float,
    headings: tuple[str, str, str] | None = None,
    conditions_title: str = "",
    conditions: Sequence[str] = (),
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Lay lanes out one under another, each from what happens today, through an arrow, to what changes and who acts.

    Every lane is as tall as its longest text and no taller. A strip under the lanes lists conditions that hold for
    all of them; it is a strip and not a lane because the conditions are not another route.

    Args:
        lanes: The lanes, at most six.
        width: Width of the diagram, inches.
        headings: A heading for each column, or ``None`` for none.
        conditions_title: Title of the strip under the lanes; no strip when empty and without conditions.
        conditions: One short text for each condition, in a row.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout.

    Raises:
        ValueError: If there are no lanes or too many, or a word does not fit its column.

    Examples:
        >>> lane = Lane("Water", "droplet-fill", "Set by habit.", "Set by a forecast.", "Association")
        >>> layout = lanes_layout([lane], width=6.5)
        >>> len(layout.blocks), len(layout.links)
        (1, 1)
    """
    count = len(lanes)
    if not 1 <= count <= MAXIMUM_LANES:
        raise ValueError(f"lanes show between 1 and {MAXIMUM_LANES} lanes, got {count}")
    before_width, after_width = BEFORE_WIDTH * width, AFTER_WIDTH * width
    actor_width = ACTOR_WIDTH * width
    check_words_fit([lane.before for lane in lanes], before_width, CAPTION_POINTS, "column")
    check_words_fit([lane.after for lane in lanes], after_width, CAPTION_POINTS, "column")
    check_words_fit([lane.actor for lane in lanes], actor_width, CAPTION_POINTS, "actor box")
    wrapped = [
        (
            wrap_text(lane.before, before_width, CAPTION_POINTS),
            wrap_text(lane.after, after_width, CAPTION_POINTS),
            wrap_text(lane.title, (TITLE_COLUMN - 0.06) * width, TITLE_POINTS),
        )
        for lane in lanes
    ]
    heights = [
        max(LANE_FLOOR, max(before.count("\n"), after.count("\n")) * CAPTION_LINE + CAPTION_LINE + LANE_PADDING)
        for before, after, _ in wrapped
    ]
    strip = bool(conditions)
    strip_height = 2 * STRIP_PADDING + 0.3 + 2 * CAPTION_LINE if strip else 0.0
    header = HEADER_ROW if title else 0.0
    heading_row = HEADING_ROW if headings else 0.0
    height = strip_height + sum(heights) + LANE_GAP * count + heading_row + header
    cards: list[Card] = []
    labels: list[Label] = []
    blocks: list[Block] = []
    links: list[Link] = []
    badges: list[Badge] = []
    rules: list[Rule] = []
    shapes: list[Shape] = []
    top = height - header
    if headings:
        centres = (BEFORE_START + BEFORE_WIDTH / 2, AFTER_START + AFTER_WIDTH / 2, ACTOR_START + ACTOR_WIDTH / 2)
        for centre, heading in zip(centres, headings, strict=True):
            labels.append(
                Label((centre * width, top - heading_row / 2), heading, "muted", -2.0, True, "center", "center")
            )
        top -= heading_row
    for lane, lane_height, (before, after, name) in zip(lanes, heights, wrapped, strict=True):
        bottom = top - lane_height
        middle = bottom + lane_height / 2
        cards.append(Card((0.0, bottom, width, lane_height), lane.role))
        rules.append(Rule((0.03, bottom + 0.08), (0.03, top - 0.08), False, lane.role, ACCENT_WIDTH))
        badges.append(Badge((0.3, middle), lane.icon, lane.role))
        labels.append(Label((0.58, middle), name, "ink", -2.0, True, "left", "center"))
        labels.append(Label((BEFORE_START * width, middle), before, "muted", -3.0, False, "left", "center"))
        links.append(Link((((BEFORE_START + BEFORE_WIDTH) * width, middle), ((AFTER_START - 0.01) * width, middle))))
        labels.append(Label((AFTER_START * width, middle), after, "ink", -3.0, False, "left", "center"))
        blocks.append(Block((ACTOR_START * width, middle - 0.24, actor_width, 0.48), lane.actor, lane.role))
        top = bottom - LANE_GAP
    if strip:
        bottom = top - strip_height + LANE_GAP
        cards.append(Card((0.0, bottom, width, strip_height - LANE_GAP), "grey"))
        labels.append(
            Label(
                (0.2, bottom + strip_height - LANE_GAP - STRIP_PADDING - 0.08),
                conditions_title,
                "subject",
                -2.0,
                True,
                "left",
                "center",
            )
        )
        span = (width - 0.4) / len(conditions)
        check_words_fit(list(conditions), span - 0.2, CAPTION_POINTS, "condition")
        for index, condition in enumerate(conditions):
            left = 0.2 + span * index
            row = bottom + STRIP_PADDING + CAPTION_LINE
            shapes.append(Shape("ellipse", (left, row - BULLET / 2, BULLET, BULLET), "subject", 0.0, False))
            labels.append(
                Label(
                    (left + 0.14, row),
                    wrap_text(condition, span - 0.2, CAPTION_POINTS),
                    "ink",
                    -3.0,
                    False,
                    "left",
                    "center",
                )
            )
    return Layout(
        tuple(blocks),
        tuple(links),
        width,
        round(height, 6),
        title,
        subtitle,
        cards=tuple(cards),
        labels=tuple(labels),
        badges=tuple(badges),
        rules=tuple(rules),
        shapes=tuple(shapes),
    )
