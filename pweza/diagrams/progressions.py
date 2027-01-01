"""Layout of forecast horizons along a line of time: a short, a medium and a long waypoint, each with its use.

A pure function that returns a ``Layout`` of inch positions; nothing here draws.
"""

from collections.abc import Sequence
from dataclasses import dataclass
import itertools

from pweza.diagrams.arrange import MARGIN, TITLE_SPACE
from pweza.diagrams.components import Badge, Label, Layout, Link, Rule
from pweza.diagrams.layout import check_words_fit, wrap_text
from pweza.diagrams.procedures import CAPTION_LINE, CAPTION_POINTS, TITLE_POINTS

MINIMUM_WAYPOINTS = 2
MAXIMUM_WAYPOINTS = 5
LINE_HEIGHT = 0.6  # height of the line above the names
BADGE_RADIUS = 0.2
NAME_GAP = 0.18
LINE_WIDTH = 1.0  # points
ARROW_ROOM = 0.35  # room after the last badge for the arrowhead


@dataclass(frozen=True, slots=True)
class Waypoint:
    """One horizon on the line of time.

    Attributes:
        name: Name of the horizon, for example ``"Short waypoint"``.
        note: What the horizon is used for, for example ``"Weeks: replenishment"``.
        icon: Name of a Bootstrap icon.
    """

    name: str
    note: str
    icon: str


def progression_layout(
    waypoints: Sequence[Waypoint], *, width: float, title: str | None = None, subtitle: str = ""
) -> Layout:
    """Lay waypoints out along a line that ends in an arrow, each a ringed icon with its name and note under it.

    Args:
        waypoints: The waypoints in order, two to five.
        width: Width of the diagram, inches.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout.

    Raises:
        ValueError: If the number of waypoints is outside two to five or a word does not fit its column.

    Examples:
        >>> waypoints = [Waypoint("Short", "Weeks", "truck"), Waypoint("Long", "Years", "building")]
        >>> layout = progression_layout(waypoints, width=5.0)
        >>> len(layout.badges), len(layout.links)
        (2, 1)
    """
    count = len(waypoints)
    if not MINIMUM_WAYPOINTS <= count <= MAXIMUM_WAYPOINTS:
        raise ValueError(
            f"a progression shows between {MINIMUM_WAYPOINTS} and {MAXIMUM_WAYPOINTS} waypoints, got {count}"
        )
    slot = (width - 2 * MARGIN) / count
    check_words_fit([waypoint.name for waypoint in waypoints], slot, TITLE_POINTS, "name")
    check_words_fit([waypoint.note for waypoint in waypoints], slot, CAPTION_POINTS, "note")
    notes = [wrap_text(waypoint.note, slot * 0.95, CAPTION_POINTS) for waypoint in waypoints]
    note_lines = max(text.count("\n") + 1 for text in notes)
    header = TITLE_SPACE if title else 0.0
    text_height = 2 * CAPTION_LINE + note_lines * CAPTION_LINE
    height = MARGIN + text_height + NAME_GAP + LINE_HEIGHT + BADGE_RADIUS + MARGIN + header
    line_y = MARGIN + text_height + NAME_GAP + BADGE_RADIUS
    centres = [MARGIN + (index + 0.5) * slot for index in range(count)]
    labels: list[Label] = []
    badges: list[Badge] = []
    for waypoint, note, centre in zip(waypoints, notes, centres, strict=True):
        badges.append(Badge((centre, line_y), waypoint.icon, "subject", False))
        name_y = line_y - BADGE_RADIUS - NAME_GAP
        labels.append(Label((centre, name_y), waypoint.name, "ink", -1.0, True, "center", "top"))
        labels.append(Label((centre, name_y - 1.5 * CAPTION_LINE), note, "muted", -3.0, False, "center", "top"))
    start = MARGIN * 0.5
    rules = [Rule((start, line_y), (centres[0] - BADGE_RADIUS, line_y), False, None, LINE_WIDTH)]
    rules.extend(
        Rule((left + BADGE_RADIUS, line_y), (right - BADGE_RADIUS, line_y), False, None, LINE_WIDTH)
        for left, right in itertools.pairwise(centres)
    )
    links = (Link(((centres[-1] + BADGE_RADIUS, line_y), (width - MARGIN * 0.5, line_y))),)
    return Layout(
        (),
        links,
        width,
        round(height, 6),
        title,
        subtitle,
        labels=tuple(labels),
        badges=tuple(badges),
        rules=tuple(rules),
    )
