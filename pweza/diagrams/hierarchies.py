"""Layout of a hierarchy: a tree of nodes with each parent centred over its children.

A pure function that returns a ``Layout`` of inch positions; nothing here draws.
"""

from dataclasses import dataclass

from pweza.diagrams.arrange import BLOCK_POINTS, MARGIN, TITLE_SPACE
from pweza.diagrams.components import Block, Layout, Rule
from pweza.diagrams.layout import check_words_fit

MAXIMUM_LEAVES = 8
MAXIMUM_DEPTH = 4
SIBLING_GAP = 0.12
NODE_HEIGHT = 0.55
LEVEL_GAP = 0.55
CONNECTOR_WIDTH = 0.8  # points


@dataclass(frozen=True, slots=True)
class Node:
    """One node of a hierarchy.

    Attributes:
        name: Label of the node.
        children: The nodes one level below, left to right.
        role: Colour role of the node's block.
    """

    name: str
    children: tuple["Node", ...] = ()
    role: str = "subject"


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


def level_bottom(top: float, level: int) -> float:
    """Lower edge of the blocks of one level.

    Args:
        top: Upper edge of the first level, inches.
        level: The level, zero for the root.

    Returns:
        The lower edge, inches.

    Examples:
        >>> level_bottom(2.0, 1) < level_bottom(2.0, 0)
        True
    """
    return top - NODE_HEIGHT - level * (NODE_HEIGHT + LEVEL_GAP)


def tree_layout(root: Node, *, width: float, title: str | None = None, subtitle: str = "") -> Layout:
    """Lay a hierarchy out from the top, with each parent centred over its children and joined to them by lines.

    Args:
        root: The top node.
        width: Width of the diagram, inches.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout.

    Raises:
        ValueError: If the tree has too many leaves or levels, or a name does not fit its block.

    Examples:
        >>> layout = tree_layout(Node("Total", (Node("A"), Node("B"))), width=3.0)
        >>> len(layout.blocks), len(layout.rules)
        (3, 4)
    """
    leaves, levels = leaf_count(root), depth(root)
    if leaves > MAXIMUM_LEAVES:
        raise ValueError(f"a tree shows at most {MAXIMUM_LEAVES} leaves, got {leaves}; group the rest")
    if levels > MAXIMUM_DEPTH:
        raise ValueError(f"a tree shows at most {MAXIMUM_DEPTH} levels, got {levels}")
    slot = (width - 2 * MARGIN) / leaves
    block_width = slot - SIBLING_GAP
    positions: list[tuple[Node, int, float]] = []
    place(root, 0, 0, positions)
    check_words_fit([node.name for node, _, _ in positions], block_width, BLOCK_POINTS, "node")
    header = TITLE_SPACE if title else 0.0
    height = 2 * MARGIN + levels * NODE_HEIGHT + (levels - 1) * LEVEL_GAP + header
    top = height - MARGIN - header

    centre_of = {id(node): MARGIN + centre * slot for node, _, centre in positions}
    blocks = tuple(
        Block(
            (centre_of[id(node)] - block_width / 2, level_bottom(top, level), block_width, NODE_HEIGHT),
            node.name,
            node.role,
        )
        for node, level, _ in reversed(positions)
    )
    rules: list[Rule] = []
    for node, level, _ in positions:
        if not node.children:
            continue
        start = level_bottom(top, level)
        bus = start - LEVEL_GAP / 2
        xs = [centre_of[id(child)] for child in node.children]
        rules.append(Rule((centre_of[id(node)], start), (centre_of[id(node)], bus), False, None, CONNECTOR_WIDTH))
        if min(xs) != max(xs):
            rules.append(Rule((min(xs), bus), (max(xs), bus), False, None, CONNECTOR_WIDTH))
        rules.extend(
            Rule((x, bus), (x, level_bottom(top, level + 1) + NODE_HEIGHT), False, None, CONNECTOR_WIDTH) for x in xs
        )
    return Layout(blocks, (), width, round(height, 6), title, subtitle, rules=tuple(rules))
