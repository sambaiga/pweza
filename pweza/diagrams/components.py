"""Diagram components as plain data: where each block and arrow goes, with no drawing library involved.

A layout is computed once and can be drawn by any renderer: ``pweza.diagrams.shapes.draw_layout`` draws it with
matplotlib onto an axes the caller owns, so another library can place a pweza diagram inside its own figure, or
read the positions and draw them its own way. Positions are inches from the bottom left corner of the diagram.
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Block:
    """One block of a diagram.

    Attributes:
        box: Left, bottom, width and height, inches.
        text: The label, before wrapping.
        role: ``"subject"``, ``"highlight"``, ``"support"`` or ``"grey"``.
        icon: Name of a Bootstrap icon drawn beside the label, or ``None``.
    """

    box: tuple[float, float, float, float]
    text: str
    role: str = "subject"
    icon: str | None = None


@dataclass(frozen=True, slots=True)
class Link:
    """One arrow of a diagram.

    Attributes:
        points: Two or more ``(x, y)`` points, inches; consecutive points differ in one coordinate only.
        label: Text beside the first segment, or ``None``.
    """

    points: tuple[tuple[float, float], ...]
    label: str | None = None


@dataclass(frozen=True, slots=True)
class Layout:
    """The blocks and arrows of a diagram and the space it needs.

    Attributes:
        blocks: The blocks, in drawing order.
        links: The arrows.
        width: Width of the diagram, inches.
        height: Height of the diagram, inches.
        title: Heading, or ``None``.
        subtitle: Line under the heading.
        origin: Lower left corner of the layout, inches; ``moved`` changes it and the heading follows.
    """

    blocks: tuple[Block, ...]
    links: tuple[Link, ...]
    width: float
    height: float
    title: str | None = None
    subtitle: str = ""
    origin: tuple[float, float] = (0.0, 0.0)

    def scaled(self, factor: float) -> "Layout":
        """The same layout with every position and size multiplied, to draw it on an axes of another unit.

        Args:
            factor: Axes units in one inch, for example 25.4 for a millimetre axes.

        Returns:
            A new layout.

        Examples:
            >>> one = Layout((Block((1, 2, 3, 4), "a"),), (), 5, 6)
            >>> bigger = one.scaled(10)
            >>> bigger.blocks[0].box, bigger.width, bigger.height
            ((10, 20, 30, 40), 50, 60)
        """
        blocks = tuple(
            Block((left * factor, bottom * factor, width * factor, height * factor), b.text, b.role, b.icon)
            for b in self.blocks
            for left, bottom, width, height in [b.box]
        )
        links = tuple(Link(tuple((x * factor, y * factor) for x, y in k.points), k.label) for k in self.links)
        origin = (self.origin[0] * factor, self.origin[1] * factor)
        return Layout(blocks, links, self.width * factor, self.height * factor, self.title, self.subtitle, origin)

    def moved(self, dx: float, dy: float) -> "Layout":
        """The same layout shifted, to place it inside a larger figure.

        Args:
            dx: Shift to the right, inches.
            dy: Shift upwards, inches.

        Returns:
            A new layout.

        Examples:
            >>> one = Layout((Block((0, 0, 1, 1), "a"),), (Link(((1, 0.5), (2, 0.5))),), 2, 1)
            >>> moved = one.moved(1, 2)
            >>> moved.blocks[0].box, moved.origin
            ((1, 2, 1, 1), (1.0, 2.0))
        """
        blocks = tuple(
            Block((x + dx, y + dy, w, h), b.text, b.role, b.icon) for b in self.blocks for x, y, w, h in [b.box]
        )
        links = tuple(Link(tuple((x + dx, y + dy) for x, y in k.points), k.label) for k in self.links)
        origin = (self.origin[0] + dx, self.origin[1] + dy)
        return Layout(blocks, links, self.width, self.height, self.title, self.subtitle, origin)
