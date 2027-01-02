"""Pure layout of a hub diagram: sources on the left, one tall block in the middle, targets on the right."""

from collections.abc import Sequence

from pweza.diagrams.arrange import ARROW_GAP, BLOCK_HEIGHT, BLOCK_POINTS, MARGIN, TITLE_SPACE
from pweza.diagrams.components import Block, Layout, Link
from pweza.diagrams.layout import check_words_fit

MAXIMUM_PER_SIDE = 4
ROW_GAP = 0.25  # space between neighbouring blocks of a column, inches


def check_side(labels: Sequence[str], roles: Sequence[str] | None, links: Sequence[str] | None, name: str) -> list[str]:
    """Check the labels, roles and arrow labels of one side of the hub and return its roles.

    Args:
        labels: The blocks of the side.
        roles: A role for each block, or ``None`` for subject blocks.
        links: A label for each arrow of the side, or ``None``.
        name: ``"source"`` or ``"target"``, for the messages.

    Returns:
        One role for each block.

    Raises:
        ValueError: If the side has no blocks or too many, or a length does not match.
    """
    count = len(labels)
    if not 1 <= count <= MAXIMUM_PER_SIDE:
        raise ValueError(f"a hub diagram shows between 1 and {MAXIMUM_PER_SIDE} {name}s, got {count}; group the rest")
    if roles is not None and len(roles) != count:
        raise ValueError(f"{name} roles has {len(roles)} entries for {count} {name}s")
    if links is not None and len(links) != count:
        raise ValueError(f"{name} links has {len(links)} entries for {count} {name}s")
    return list(roles) if roles is not None else ["subject"] * count


def routes_layout(
    sources: Sequence[str],
    hub: str,
    targets: Sequence[str],
    *,
    width: float,
    hub_role: str = "highlight",
    source_roles: Sequence[str] | None = None,
    target_roles: Sequence[str] | None = None,
    source_links: Sequence[str] | None = None,
    target_links: Sequence[str] | None = None,
    gap: float = ARROW_GAP,
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Where the blocks and arrows of a hub diagram go; no drawing library is needed.

    The hub is as tall as the taller column, so that every arrow is a straight horizontal line from a source or to a
    target. A column with fewer blocks than the other is centred against the hub.

    Args:
        sources: Labels of the blocks that feed the hub, top first, at most four.
        hub: Label of the hub block.
        targets: Labels of the blocks that the hub feeds, top first, at most four.
        width: Width of the diagram, inches.
        hub_role: Colour role of the hub.
        source_roles: A role for each source.
        target_roles: A role for each target.
        source_links: A short label for each arrow into the hub, such as a weight.
        target_links: A short label for each arrow out of the hub.
        gap: Space between a column and the hub, where the arrows run, inches.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout, whose lower left corner is the origin.

    Raises:
        ValueError: If a side has no blocks or too many, a length does not match, or the blocks are too narrow for
            their longest word.

    Examples:
        >>> layout = routes_layout(["a", "b"], "hub", ["c"], width=5.0)
        >>> len(layout.blocks), len(layout.links)
        (4, 3)
    """
    source_colours = check_side(sources, source_roles, source_links, "source")
    target_colours = check_side(targets, target_roles, target_links, "target")
    block_width = (width - 2 * MARGIN - 2 * gap) / 3
    if block_width <= 0:
        raise ValueError(f"the blocks do not fit in {width} inches; use a larger width")
    check_words_fit([*sources, hub, *targets], block_width, BLOCK_POINTS, "block")
    rows = max(len(sources), len(targets))
    pitch = BLOCK_HEIGHT + ROW_GAP
    extent = rows * BLOCK_HEIGHT + (rows - 1) * ROW_GAP
    left = MARGIN
    hub_left = left + block_width + gap
    right = hub_left + block_width + gap
    blocks = [Block((hub_left, MARGIN, block_width, extent), hub, hub_role)]
    links: list[Link] = []
    for column, labels, colours, arrows, inward in (
        (left, sources, source_colours, source_links, True),
        (right, targets, target_colours, target_links, False),
    ):
        top = MARGIN + extent - (rows - len(labels)) * pitch / 2 - BLOCK_HEIGHT
        for index, (text, role) in enumerate(zip(labels, colours, strict=True)):
            bottom = top - index * pitch
            blocks.append(Block((column, bottom, block_width, BLOCK_HEIGHT), text, role))
            middle = bottom + BLOCK_HEIGHT / 2
            label = arrows[index] if arrows else None
            inner, outer = (column + block_width, hub_left) if inward else (hub_left + block_width, right)
            span = ((inner, middle), (outer, middle))
            links.append(Link(span, label))
    header = TITLE_SPACE if title else 0
    return Layout(tuple(blocks), tuple(links), width, round(extent + 2 * MARGIN + header, 6), title, subtitle)
