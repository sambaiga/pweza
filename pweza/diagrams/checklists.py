"""Pure layout of a checklist: one row for each item, with a tick when it holds and a cross when it does not."""

from collections.abc import Sequence

from pweza.diagrams.arrange import MARGIN, TITLE_SPACE
from pweza.diagrams.components import Badge, Label, Layout

MAXIMUM_ITEMS = 8
ROW_HEIGHT = 0.42  # inches
BADGE_SPACE = 0.42  # width taken by the mark, inches
TICK_ICON = "check-lg"
CROSS_ICON = "x-lg"


def checklist_layout(
    items: Sequence[str],
    passed: Sequence[bool],
    *,
    width: float = 2.6,
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Where the marks and labels of a checklist go; no drawing library is needed.

    An item that holds gets a ring badge with a tick in the subject colour and ink text. An item that does not hold
    gets a muted cross and muted text, so the eye goes to what remains available.

    Args:
        items: Text of each row, top first, at most eight.
        passed: Whether each item holds.
        width: Width of the diagram in inches.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout, whose lower left corner is the origin.

    Raises:
        ValueError: If there are no items or too many, or ``passed`` has another length.

    Examples:
        >>> layout = checklist_layout(["Storage", "No action"], [True, False])
        >>> len(layout.badges), len(layout.labels)
        (2, 2)
    """
    count = len(items)
    if not 1 <= count <= MAXIMUM_ITEMS:
        raise ValueError(f"a checklist shows between 1 and {MAXIMUM_ITEMS} items, got {count}")
    if len(passed) != count:
        raise ValueError(f"passed has {len(passed)} entries for {count} items")
    header = TITLE_SPACE if title else 0.0
    height = count * ROW_HEIGHT + 2 * MARGIN + header
    badges: list[Badge] = []
    labels: list[Label] = []
    for index, (text, holds) in enumerate(zip(items, passed, strict=True)):
        middle = height - MARGIN - header - (index + 0.5) * ROW_HEIGHT
        badges.append(
            Badge(
                (MARGIN + BADGE_SPACE / 2, middle),
                TICK_ICON if holds else CROSS_ICON,
                "subject" if holds else "muted",
                False,
            )
        )
        labels.append(Label((MARGIN + BADGE_SPACE + 0.08, middle), text, "ink" if holds else "muted", size=0.0))
    return Layout((), (), width, round(height, 6), title, subtitle, badges=tuple(badges), labels=tuple(labels))
