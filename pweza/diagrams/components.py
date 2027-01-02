"""Diagram components as plain data: where each shape goes, with no drawing library involved.

A layout is computed once and can be drawn by any renderer: ``pweza.diagrams.shapes.draw_layout`` draws it with
matplotlib onto an axes the caller owns, so another library can place a pweza diagram inside its own figure, or
read the positions and draw them its own way. Positions are inches from the bottom left corner of the diagram.

Every component has one method, ``transformed``, that multiplies positions by a factor and then shifts them; moving
and scaling a whole layout are two uses of it.
"""

from dataclasses import dataclass

Box = tuple[float, float, float, float]
Point = tuple[float, float]


def transform_box(box: Box, factor: float, dx: float, dy: float) -> Box:
    """A box (left, bottom, width, height) scaled by a factor and then shifted.

    Args:
        box: Left, bottom, width and height.
        factor: Multiplier of every length.
        dx: Shift to the right, after scaling.
        dy: Shift upwards, after scaling.

    Returns:
        The new box.

    Examples:
        >>> transform_box((1.0, 2.0, 3.0, 4.0), 10.0, 1.0, 2.0)
        (11.0, 22.0, 30.0, 40.0)
    """
    left, bottom, width, height = box
    return (left * factor + dx, bottom * factor + dy, width * factor, height * factor)


def transform_point(point: Point, factor: float, dx: float, dy: float) -> Point:
    """A point scaled by a factor and then shifted.

    Args:
        point: The ``(x, y)`` position.
        factor: Multiplier of every coordinate.
        dx: Shift to the right, after scaling.
        dy: Shift upwards, after scaling.

    Returns:
        The new point.

    Examples:
        >>> transform_point((1.0, 2.0), 10.0, 1.0, 2.0)
        (11.0, 22.0)
    """
    return (point[0] * factor + dx, point[1] * factor + dy)


@dataclass(frozen=True, slots=True)
class Block:
    """One block of a diagram.

    Attributes:
        box: Left, bottom, width and height, inches.
        text: The label, before wrapping.
        role: ``"subject"``, ``"highlight"``, ``"support"``, ``"muted"`` or ``"grey"``.
        icon: Name of a Bootstrap icon drawn beside the label, or ``None``.
    """

    box: Box
    text: str
    role: str = "subject"
    icon: str | None = None

    def transformed(self, factor: float, dx: float, dy: float) -> "Block":
        """The block scaled and then shifted.

        Args:
            factor: Multiplier of every length.
            dx: Shift to the right.
            dy: Shift upwards.

        Returns:
            A new block.
        """
        return Block(transform_box(self.box, factor, dx, dy), self.text, self.role, self.icon)


@dataclass(frozen=True, slots=True)
class Link:
    """One arrow of a diagram.

    Attributes:
        points: Two or more ``(x, y)`` points, inches; consecutive points differ in one coordinate only.
        label: Text beside the first segment, or ``None``.
        role: Colour role of the arrow, or ``None`` for muted grey.
    """

    points: tuple[Point, ...]
    label: str | None = None
    role: str | None = None

    def transformed(self, factor: float, dx: float, dy: float) -> "Link":
        """The arrow scaled and then shifted.

        Args:
            factor: Multiplier of every length.
            dx: Shift to the right.
            dy: Shift upwards.

        Returns:
            A new link.
        """
        return Link(tuple(transform_point(point, factor, dx, dy) for point in self.points), self.label, self.role)


@dataclass(frozen=True, slots=True)
class Card:
    """A plain panel behind other shapes.

    Attributes:
        box: Left, bottom, width and height, inches.
        role: Colour role of the tint, or ``None`` for white with a hairline edge.
    """

    box: Box
    role: str | None = None

    def transformed(self, factor: float, dx: float, dy: float) -> "Card":
        """The card scaled and then shifted.

        Args:
            factor: Multiplier of every length.
            dx: Shift to the right.
            dy: Shift upwards.

        Returns:
            A new card.
        """
        return Card(transform_box(self.box, factor, dx, dy), self.role)


@dataclass(frozen=True, slots=True)
class Group:
    """A dashed outline around shapes that belong together, with an optional name at its top left.

    Attributes:
        box: Left, bottom, width and height, inches.
        name: Text at the top left inside the outline, or an empty string.
    """

    box: Box
    name: str = ""

    def transformed(self, factor: float, dx: float, dy: float) -> "Group":
        """The group scaled and then shifted.

        Args:
            factor: Multiplier of every length.
            dx: Shift to the right.
            dy: Shift upwards.

        Returns:
            A new group.
        """
        return Group(transform_box(self.box, factor, dx, dy), self.name)


@dataclass(frozen=True, slots=True)
class Label:
    """A piece of text.

    Attributes:
        position: Anchor of the text, inches.
        text: The text; a newline starts a new line.
        tone: ``"ink"``, ``"muted"``, ``"subject"`` or ``"highlight"``.
        size: Font size relative to the style's base size, in points (negative is smaller).
        bold: Whether the text is bold.
        align: ``"left"``, ``"center"`` or ``"right"`` of the anchor.
        valign: ``"center"``, ``"top"``, ``"bottom"`` or ``"baseline"`` of the anchor.
    """

    position: Point
    text: str
    tone: str = "ink"
    size: float = -2.0
    bold: bool = False
    align: str = "left"
    valign: str = "center"

    def transformed(self, factor: float, dx: float, dy: float) -> "Label":
        """The label scaled and then shifted; its font size is not scaled.

        Args:
            factor: Multiplier of every length.
            dx: Shift to the right.
            dy: Shift upwards.

        Returns:
            A new label.
        """
        moved = transform_point(self.position, factor, dx, dy)
        return Label(moved, self.text, self.tone, self.size, self.bold, self.align, self.valign)


@dataclass(frozen=True, slots=True)
class Badge:
    """A Bootstrap icon in a round badge.

    Attributes:
        centre: Centre, inches.
        icon: Name of a Bootstrap icon.
        role: Colour role of the disc or ring.
        filled: Whether the disc is solid.
    """

    centre: Point
    icon: str
    role: str = "subject"
    filled: bool = True

    def transformed(self, factor: float, dx: float, dy: float) -> "Badge":
        """The badge scaled and then shifted.

        Args:
            factor: Multiplier of every length.
            dx: Shift to the right.
            dy: Shift upwards.

        Returns:
            A new badge.
        """
        return Badge(transform_point(self.centre, factor, dx, dy), self.icon, self.role, self.filled)


@dataclass(frozen=True, slots=True)
class Glyph:
    """A Bootstrap icon drawn alone, without a badge, such as a truck over an arrow.

    Attributes:
        centre: Centre, inches.
        icon: Name of a Bootstrap icon.
        tone: Text tone of the glyph: ``"ink"``, ``"muted"``, ``"subject"`` or ``"highlight"``.
        size: Size of the glyph, points.
    """

    centre: Point
    icon: str
    tone: str = "ink"
    size: float = 9.0

    def transformed(self, factor: float, dx: float, dy: float) -> "Glyph":
        """The glyph moved; its size in points does not change.

        Args:
            factor: Multiplier of every length.
            dx: Shift to the right.
            dy: Shift upwards.

        Returns:
            A new glyph.
        """
        return Glyph(transform_point(self.centre, factor, dx, dy), self.icon, self.tone, self.size)


@dataclass(frozen=True, slots=True)
class Pictogram:
    """A flat drawing of a thing that stands on the ground, such as a factory or a house.

    Attributes:
        base: The middle of the bottom edge, inches.
        name: Name of a pictogram, one of ``pweza.diagrams.pictograms.PICTOGRAM_NAMES``.
        height: Height of the drawing, inches.
        role: Colour role of its windows and accents.
    """

    base: Point
    name: str
    height: float
    role: str = "support"

    def transformed(self, factor: float, dx: float, dy: float) -> "Pictogram":
        """The pictogram scaled and then shifted.

        Args:
            factor: Multiplier of every length.
            dx: Shift to the right, after scaling.
            dy: Shift upwards, after scaling.

        Returns:
            A new pictogram.
        """
        return Pictogram(transform_point(self.base, factor, dx, dy), self.name, self.height * factor, self.role)


@dataclass(frozen=True, slots=True)
class Rule:
    """A plain straight line.

    Attributes:
        start: One end, inches.
        end: The other end, inches.
        dashed: Whether the line is dashed.
        role: Colour role, or ``None`` for muted grey.
        width: Line width, points.
    """

    start: Point
    end: Point
    dashed: bool = False
    role: str | None = None
    width: float = 0.6

    def transformed(self, factor: float, dx: float, dy: float) -> "Rule":
        """The rule scaled and then shifted.

        Args:
            factor: Multiplier of every length.
            dx: Shift to the right.
            dy: Shift upwards.

        Returns:
            A new rule.
        """
        return Rule(
            transform_point(self.start, factor, dx, dy),
            transform_point(self.end, factor, dx, dy),
            self.dashed,
            self.role,
            self.width,
        )


@dataclass(frozen=True, slots=True)
class Region:
    """An empty box that the caller draws into, for example the sketch of a step.

    Attributes:
        box: Left, bottom, width and height, inches.
        name: What the region is for, so a caller can tell several apart.
    """

    box: Box
    name: str = ""

    def transformed(self, factor: float, dx: float, dy: float) -> "Region":
        """The region scaled and then shifted.

        Args:
            factor: Multiplier of every length.
            dx: Shift to the right.
            dy: Shift upwards.

        Returns:
            A new region.
        """
        return Region(transform_box(self.box, factor, dx, dy), self.name)


@dataclass(frozen=True, slots=True)
class Shape:
    """A solid shape: an ellipse, a rounded bar or a wedge of a ring.

    Attributes:
        kind: ``"ellipse"``, ``"bar"`` or ``"wedge"``.
        box: Left, bottom, width and height, inches. A wedge is cut from the circle that fills its box.
        role: Colour role.
        tint: Share of white mixed into the fill, from 0 (the role's own colour) to 1; ``None`` for the default
            pale fill.
        outline: Whether the shape has an edge in the role's colour.
        start: First angle of a wedge, degrees anticlockwise from the right.
        end: Last angle of a wedge, degrees.
        thickness: Width of a wedge's ring, inches; 0 for a full wedge.
        raised: Whether the shape is drawn above the lines, for a hub on a needle.
        opacity: Opacity of the fill from 0 to 1, so that shapes that overlap show one another through the overlap.
    """

    kind: str
    box: Box
    role: str = "subject"
    tint: float | None = None
    outline: bool = True
    start: float = 0.0
    end: float = 360.0
    thickness: float = 0.0
    raised: bool = False
    opacity: float = 1.0

    def transformed(self, factor: float, dx: float, dy: float) -> "Shape":
        """The shape scaled and then shifted.

        Args:
            factor: Multiplier of every length.
            dx: Shift to the right.
            dy: Shift upwards.

        Returns:
            A new shape.
        """
        return Shape(
            self.kind,
            transform_box(self.box, factor, dx, dy),
            self.role,
            self.tint,
            self.outline,
            self.start,
            self.end,
            self.thickness * factor,
            self.raised,
            self.opacity,
        )


@dataclass(frozen=True, slots=True)
class Layout:
    """The shapes of a diagram and the space it needs.

    Attributes:
        blocks: The blocks, in drawing order.
        links: The arrows.
        width: Width of the diagram, inches.
        height: Height of the diagram, inches.
        title: Heading, or ``None``.
        subtitle: Line under the heading.
        origin: Lower left corner of the layout, inches; ``moved`` changes it and the heading follows.
        cards: Panels behind other shapes.
        labels: Pieces of text.
        badges: Icons in round badges.
        rules: Plain lines.
        groups: Dashed outlines around shapes that belong together.
        regions: Empty boxes for the caller to draw into.
        shapes: Ellipses, bars and wedges, drawn behind the blocks.
        glyphs: Icons drawn alone.
        pictograms: Flat drawings of things that stand on the ground.
    """

    blocks: tuple[Block, ...]
    links: tuple[Link, ...]
    width: float
    height: float
    title: str | None = None
    subtitle: str = ""
    origin: Point = (0.0, 0.0)
    cards: tuple[Card, ...] = ()
    labels: tuple[Label, ...] = ()
    badges: tuple[Badge, ...] = ()
    rules: tuple[Rule, ...] = ()
    groups: tuple[Group, ...] = ()
    regions: tuple[Region, ...] = ()
    shapes: tuple[Shape, ...] = ()
    glyphs: tuple[Glyph, ...] = ()
    pictograms: tuple[Pictogram, ...] = ()

    def transformed(self, factor: float, dx: float, dy: float) -> "Layout":
        """The layout with every position multiplied by a factor and then shifted.

        Args:
            factor: Multiplier of every length.
            dx: Shift to the right, after scaling.
            dy: Shift upwards, after scaling.

        Returns:
            A new layout.
        """
        return Layout(
            tuple(item.transformed(factor, dx, dy) for item in self.blocks),
            tuple(item.transformed(factor, dx, dy) for item in self.links),
            self.width * factor,
            self.height * factor,
            self.title,
            self.subtitle,
            transform_point(self.origin, factor, dx, dy),
            tuple(item.transformed(factor, dx, dy) for item in self.cards),
            tuple(item.transformed(factor, dx, dy) for item in self.labels),
            tuple(item.transformed(factor, dx, dy) for item in self.badges),
            tuple(item.transformed(factor, dx, dy) for item in self.rules),
            tuple(item.transformed(factor, dx, dy) for item in self.groups),
            tuple(item.transformed(factor, dx, dy) for item in self.regions),
            tuple(item.transformed(factor, dx, dy) for item in self.shapes),
            tuple(item.transformed(factor, dx, dy) for item in self.glyphs),
            tuple(item.transformed(factor, dx, dy) for item in self.pictograms),
        )

    def scaled(self, factor: float) -> "Layout":
        """The same layout with every position and size multiplied, to draw it on an axes of another unit.

        Args:
            factor: Axes units in one inch, for example 25.4 for a millimetre axes.

        Returns:
            A new layout.

        Examples:
            >>> one = Layout((Block((1.0, 2.0, 3.0, 4.0), "a"),), (), 5.0, 6.0)
            >>> bigger = one.scaled(10.0)
            >>> bigger.blocks[0].box, bigger.width, bigger.height
            ((10.0, 20.0, 30.0, 40.0), 50.0, 60.0)
        """
        return self.transformed(factor, 0.0, 0.0)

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
            ((1.0, 2.0, 1.0, 1.0), (1.0, 2.0))
        """
        return self.transformed(1.0, dx, dy)
