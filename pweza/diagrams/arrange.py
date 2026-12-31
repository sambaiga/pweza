"""Pure layout of block diagrams: where each block and arrow goes, with no drawing library involved.

``flow_layout`` arranges steps from left to right and ``stack_layout`` arranges layers from top to bottom. Both
return a ``Layout`` of inch positions that any renderer can draw.
"""

from collections.abc import Sequence

from pweza.diagrams.components import Block, Layout, Link
from pweza.diagrams.layout import check_words_fit, share_row

MARGIN = 0.1
ARROW_GAP = 0.6  # space between neighbouring blocks, which an arrow crosses
BLOCK_HEIGHT = 0.9
BLOCK_HEIGHT_WITH_ICON = 1.15  # room for an icon above two or three lines of text
TITLE_SPACE = 0.55  # height kept above the blocks for a title and subtitle
LAYER_HEIGHT = 0.6
LAYER_GAP = 0.4
MAXIMUM_STEPS = 6
BLOCK_POINTS = 8.0  # font size, points, that block labels are checked for: the style's base size less two


def check_steps(
    steps: Sequence[str], roles: Sequence[str] | None, highlight: int | None, links: Sequence[str] | None
) -> list[str]:
    """Check the arguments shared by the builders and return the roles of the blocks.

    Args:
        steps: Labels of the blocks.
        roles: One role per block, or ``None`` for subject blocks.
        highlight: Index of the one block to notice, or ``None``.
        links: Labels of the arrows between blocks, or ``None``.

    Returns:
        One role per block.

    Raises:
        ValueError: If there are no steps or too many, or a length or index does not match.
    """
    count = len(steps)
    if not 1 <= count <= MAXIMUM_STEPS:
        raise ValueError(f"a diagram shows between 1 and {MAXIMUM_STEPS} steps, got {count}; group the rest")
    if roles is not None and len(roles) != count:
        raise ValueError(f"roles has {len(roles)} entries for {count} steps")
    if links is not None and len(links) != count - 1:
        raise ValueError(f"links has {len(links)} entries; {count} steps need {count - 1}")
    if highlight is not None and not 0 <= highlight < count:
        raise ValueError(f"highlight {highlight} is not a step index below {count}")
    chosen = list(roles) if roles is not None else ["subject"] * count
    if highlight is not None:
        chosen[highlight] = "highlight"
    return chosen


def check_icons(icons: Sequence[str | None] | None, count: int) -> list[str | None]:
    """Check that there is one icon entry per block and return them.

    Args:
        icons: Icon names, or ``None`` for no icons.
        count: Number of blocks.

    Returns:
        One icon name or ``None`` per block.

    Raises:
        ValueError: If the number of entries differs from the number of blocks.
    """
    if icons is None:
        return [None] * count
    if len(icons) != count:
        raise ValueError(f"icons has {len(icons)} entries for {count} blocks")
    return list(icons)


def flow_layout(
    steps: Sequence[str],
    *,
    width: float,
    highlight: int | None = None,
    roles: Sequence[str] | None = None,
    links: Sequence[str] | None = None,
    icons: Sequence[str | None] | None = None,
    gap: float = ARROW_GAP,
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Where the blocks and arrows of a left-to-right flow go; no drawing library is needed.

    Args:
        steps: Labels of the blocks, at most six.
        width: Width of the diagram, inches.
        highlight: Index of the block to notice.
        roles: A role for each block.
        links: A short label for each arrow between blocks.
        icons: A Bootstrap icon name for each block, or ``None`` for a block without one.
        gap: Space between neighbouring blocks, where an arrow crosses, inches.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout, whose lower left corner is the origin.

    Raises:
        ValueError: If a count, length or index does not match, or the blocks do not fit or are too narrow for
            their longest word.

    Examples:
        >>> flow_layout(["a", "b"], width=3.0).height
        1.1
    """
    chosen = check_steps(steps, roles, highlight, links)
    pictures = check_icons(icons, len(steps))
    header = TITLE_SPACE if title else 0
    block_height = BLOCK_HEIGHT_WITH_ICON if any(pictures) else BLOCK_HEIGHT
    block_width, lefts = share_row(width, len(steps), gap, MARGIN)
    check_words_fit(steps, block_width, BLOCK_POINTS, "step")
    blocks = tuple(
        Block((left, MARGIN, block_width, block_height), text, role, picture)
        for left, text, role, picture in zip(lefts, steps, chosen, pictures, strict=True)
    )
    middle = MARGIN + block_height / 2
    arrows = tuple(
        Link(((left + block_width, middle), (left + block_width + gap, middle)), links[index] if links else None)
        for index, left in enumerate(lefts[:-1])
    )
    return Layout(blocks, arrows, width, round(block_height + 2 * MARGIN + header, 6), title, subtitle)


def stack_layout(
    layers: Sequence[str],
    *,
    width: float,
    highlight: int | None = None,
    roles: Sequence[str] | None = None,
    links: Sequence[str] | None = None,
    icons: Sequence[str | None] | None = None,
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Where the blocks and arrows of a top-to-bottom stack go; no drawing library is needed.

    Args:
        layers: Labels of the blocks, at most six, first at the top.
        width: Width of the diagram, inches.
        highlight: Index of the block to notice.
        roles: A role for each block.
        links: A short label for each arrow between blocks.
        icons: A Bootstrap icon name for each block, or ``None`` for a block without one.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout, whose lower left corner is the origin.

    Raises:
        ValueError: If a count, length or index does not match.

    Examples:
        >>> stack_layout(["a", "b"], width=3.0).height
        1.8
    """
    chosen = check_steps(layers, roles, highlight, links)
    pictures = check_icons(icons, len(layers))
    count = len(layers)
    header = TITLE_SPACE if title else 0
    height = 2 * MARGIN + count * LAYER_HEIGHT + (count - 1) * LAYER_GAP + header
    top = height - MARGIN - header
    bottoms = [top - LAYER_HEIGHT - index * (LAYER_HEIGHT + LAYER_GAP) for index in range(count)]
    blocks = tuple(
        Block((MARGIN, bottom, width - 2 * MARGIN, LAYER_HEIGHT), text, role, picture)
        for bottom, text, role, picture in zip(bottoms, layers, chosen, pictures, strict=True)
    )
    arrows = tuple(
        Link(((width / 2, bottom), (width / 2, bottom - LAYER_GAP)), links[index] if links else None)
        for index, bottom in enumerate(bottoms[:-1])
    )
    return Layout(blocks, arrows, width, round(height, 6), title, subtitle)
