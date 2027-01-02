"""Stack several layouts into one, so that two diagrams share a figure under one heading each.

A pure function of layouts; nothing here draws.
"""

from collections.abc import Sequence
from dataclasses import replace

from pweza.diagrams.arrange import MARGIN, TITLE_SPACE
from pweza.diagrams.components import Label, Layout

HEADING_SIZE = 0.0  # points above the nominal label size
HEADING_DROP = 0.18  # from the top of a lower part down to the baseline of its heading, inches
HEADING_ROOM = 0.32  # height a lower part keeps for its heading, in place of the space kept for a title, inches


def stack_layouts(layouts: Sequence[Layout], *, gap: float = 0.15) -> Layout:
    """Stack layouts from the top down into one layout as wide as the widest.

    The title of the first layout stays its heading. The title of each later layout becomes a bold label at the left
    of its part, so that the parts read as sections of one figure.

    Args:
        layouts: The layouts from the top, at least one.
        gap: Space between two parts, inches.

    Returns:
        One layout that holds every component of every part.

    Raises:
        ValueError: If no layout is given.

    Examples:
        >>> one = Layout((), (), 2.0, 1.0)
        >>> two = Layout((), (), 3.0, 1.5)
        >>> stacked = stack_layouts([one, two], gap=0.5)
        >>> stacked.width, stacked.height
        (3.0, 3.0)
    """
    if not layouts:
        raise ValueError("stack at least one layout")
    width = max(layout.width for layout in layouts)
    heights = [
        layout.height - TITLE_SPACE + HEADING_ROOM if position > 0 and layout.title else layout.height
        for position, layout in enumerate(layouts)
    ]
    height = sum(heights) + gap * (len(layouts) - 1)
    parts: list[Layout] = []
    top = height
    for position, (layout, used) in enumerate(zip(layouts, heights, strict=True)):
        top -= used
        part = layout.moved(0.0, top)
        if position > 0 and layout.title:
            heading = Label(
                (MARGIN, top + used - HEADING_DROP), layout.title, "ink", HEADING_SIZE, True, "left", "center"
            )
            part = replace(part, title=None, labels=(heading, *part.labels))
        parts.append(part)
        top -= gap
    first = parts[0]
    return Layout(
        tuple(block for part in parts for block in part.blocks),
        tuple(link for part in parts for link in part.links),
        width,
        round(height, 6),
        first.title,
        first.subtitle,
        (0.0, 0.0),
        tuple(item for part in parts for item in part.cards),
        tuple(item for part in parts for item in part.labels),
        tuple(item for part in parts for item in part.badges),
        tuple(item for part in parts for item in part.rules),
        tuple(item for part in parts for item in part.groups),
        tuple(item for part in parts for item in part.regions),
        tuple(item for part in parts for item in part.shapes),
        tuple(item for part in parts for item in part.glyphs),
        tuple(item for part in parts for item in part.pictograms),
    )
