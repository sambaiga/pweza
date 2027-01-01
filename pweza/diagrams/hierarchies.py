"""Layout of a hierarchy: a tree of nodes with each parent centred over its children.

A pure function that returns a ``Layout`` of inch positions; nothing here draws.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from pweza.diagrams.arrange import BLOCK_POINTS, MARGIN, TITLE_SPACE
from pweza.diagrams.components import Badge, Block, Label, Layout, Rule
from pweza.diagrams.layout import check_words_fit

MAXIMUM_LEAVES = 8
MAXIMUM_DEPTH = 4
SIBLING_GAP = 0.12
NODE_HEIGHT = 0.55
LEVEL_GAP = 0.55
CONNECTOR_WIDTH = 0.8  # points
ICON_HALF = 0.17  # radius of an icon disc, inches
LEVEL_COLUMN = 0.2  # share of the width kept for the names of the levels
CAPTION_ROOM = 0.28  # height under the lowest icon disc for its name


@dataclass(frozen=True, slots=True)
class Node:
    """One node of a hierarchy.

    Attributes:
        name: Label of the node.
        children: The nodes one level below, left to right.
        role: Colour role of the node's block or disc.
        icon: Name of a Bootstrap icon; the node is then a disc with the icon, ringed for a parent and solid for a
            leaf, and its name is written under it unless the levels are named.
    """

    name: str
    children: tuple["Node", ...] = ()
    role: str = "subject"
    icon: str | None = None


def leaf_count(node: Node) -> int:
    """Number of nodes without children at or below a node.

    Args:
        node: The node.

    Returns:
        The number of leaves; a node without children counts as one.

    Examples:
        >>> leaf_count(Node("Total", (Node("A"), Node("B"))))
        2
    """
    if not node.children:
        return 1
    return sum(leaf_count(child) for child in node.children)


def depth(node: Node) -> int:
    """Number of levels at or below a node, counting the node's own.

    Args:
        node: The node.

    Returns:
        One for a node without children.

    Examples:
        >>> depth(Node("Total", (Node("A"),)))
        2
    """
    return 1 + max((depth(child) for child in node.children), default=0)


def place(node: Node, level: int, first_leaf: int, positions: list[tuple[Node, int, float]]) -> float:
    """Record the level and the centre of a node and of everything below it, in leaf units.

    Args:
        node: The node to place.
        level: Its level, zero for the root.
        first_leaf: Index of the first leaf at or below it.
        positions: The list the placements are appended to, as ``(node, level, centre)`` with the centre counted in
            leaves from the left edge.

    Returns:
        The centre of the node.
    """
    if not node.children:
        centre = first_leaf + 0.5
    else:
        centres = []
        cursor = first_leaf
        for child in node.children:
            centres.append(place(child, level + 1, cursor, positions))
            cursor += leaf_count(child)
        centre = (centres[0] + centres[-1]) / 2
    positions.append((node, level, centre))
    return centre


def level_centre(top: float, level: int) -> float:
    """Height of the centres of the nodes of one level.

    Args:
        top: Upper edge of the first level, inches.
        level: The level, zero for the root.

    Returns:
        The height, inches.

    Examples:
        >>> level_centre(2.0, 1) < level_centre(2.0, 0)
        True
    """
    return top - NODE_HEIGHT / 2 - level * (NODE_HEIGHT + LEVEL_GAP)


def half_height(node: Node) -> float:
    """Half the height of a node: that of its disc when it has an icon, otherwise that of its block.

    Args:
        node: The node.

    Returns:
        Half the height, inches.

    Examples:
        >>> half_height(Node("a", icon="house")) < half_height(Node("a"))
        True
    """
    return ICON_HALF if node.icon else NODE_HEIGHT / 2


def tree_layout(
    root: Node,
    *,
    width: float,
    levels: Sequence[str] = (),
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Lay a hierarchy out from the top, with each parent centred over its children and joined to them by lines.

    Args:
        root: The top node.
        width: Width of the diagram, inches.
        levels: The name of each level from the top, written at the left; none when empty.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout.

    Raises:
        ValueError: If the tree has too many leaves or levels, the names of the levels do not match the depth, or
            a name does not fit its block.

    Examples:
        >>> layout = tree_layout(Node("Total", (Node("A"), Node("B"))), width=3.0)
        >>> len(layout.blocks), len(layout.rules)
        (3, 4)
    """
    leaves, rows = leaf_count(root), depth(root)
    if leaves > MAXIMUM_LEAVES:
        raise ValueError(f"a tree shows at most {MAXIMUM_LEAVES} leaves, got {leaves}; group the rest")
    if rows > MAXIMUM_DEPTH:
        raise ValueError(f"a tree shows at most {MAXIMUM_DEPTH} levels, got {rows}")
    if levels and len(levels) != rows:
        raise ValueError(f"levels has {len(levels)} names for a tree of {rows} levels")
    left_room = LEVEL_COLUMN * width if levels else 0.0
    slot = (width - 2 * MARGIN - left_room) / leaves
    block_width = slot - SIBLING_GAP
    positions: list[tuple[Node, int, float]] = []
    place(root, 0, 0, positions)
    check_words_fit([node.name for node, _, _ in positions], block_width, BLOCK_POINTS, "node")
    header = TITLE_SPACE if title else 0.0
    captions = CAPTION_ROOM if not levels and any(node.icon for node, _, _ in positions) else 0.0
    height = 2 * MARGIN + rows * NODE_HEIGHT + (rows - 1) * LEVEL_GAP + header + captions
    top = height - MARGIN - header
    centre_of = {id(node): MARGIN + left_room + centre * slot for node, _, centre in positions}
    blocks: list[Block] = []
    badges: list[Badge] = []
    labels: list[Label] = []
    for node, level, _ in reversed(positions):
        x, y = centre_of[id(node)], level_centre(top, level)
        if node.icon:
            badges.append(Badge((x, y), node.icon, node.role, not node.children))
            if not levels:
                labels.append(Label((x, y - ICON_HALF - 0.06), node.name, "muted", -3.0, False, "center", "top"))
        else:
            blocks.append(
                Block((x - block_width / 2, y - NODE_HEIGHT / 2, block_width, NODE_HEIGHT), node.name, node.role)
            )
    labels.extend(
        Label((MARGIN, level_centre(top, level)), name, "ink", -2.0, True, "left", "center")
        for level, name in enumerate(levels)
    )
    rules: list[Rule] = []
    for node, level, _ in positions:
        if not node.children:
            continue
        start = level_centre(top, level) - half_height(node) - (0.2 if node.icon and not levels else 0.0)
        bus = (start + level_centre(top, level + 1) + half_height(node.children[0])) / 2
        xs = [centre_of[id(child)] for child in node.children]
        rules.append(Rule((centre_of[id(node)], start), (centre_of[id(node)], bus), False, None, CONNECTOR_WIDTH))
        if min(xs) != max(xs):
            rules.append(Rule((min(xs), bus), (max(xs), bus), False, None, CONNECTOR_WIDTH))
        rules.extend(
            Rule((x, bus), (x, level_centre(top, level + 1) + half_height(child)), False, None, CONNECTOR_WIDTH)
            for x, child in zip(xs, node.children, strict=True)
        )
    return Layout(
        tuple(blocks),
        (),
        width,
        round(height, 6),
        title,
        subtitle,
        rules=tuple(rules),
        labels=tuple(labels),
        badges=tuple(badges),
    )
