"""The canvas of a diagram: one figure, one axes in inches or millimetres, and the shapes drawn on it."""

from dataclasses import dataclass
import re

from matplotlib.axes import Axes
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from pweza.diagrams.badges import draw_badge, draw_card, draw_pill
from pweza.diagrams.components import Layout
from pweza.diagrams.fills import draw_gradient
from pweza.diagrams.layout import MILLIMETRES_PER_INCH
from pweza.diagrams.lines import draw_bracket, draw_curved_arrow, draw_leader, draw_line
from pweza.diagrams.plotarea import PlotArea
from pweza.diagrams.scene import draw_layout
from pweza.diagrams.shapes import ARROW_WEIGHT, draw_arrow, draw_block, draw_chip, draw_header
from pweza.settings import current_style
from pweza.sizes import figure_size
from pweza.style import Style, preset

UNITS = {"in": 1.0, "mm": MILLIMETRES_PER_INCH}
PANEL_TAG = re.compile(r"^\([a-z]\) ")
CROP_TOLERANCE = 0.008  # inches by which a label may overhang the cropped panel and still be kept


@dataclass(frozen=True, slots=True)
class Canvas:
    """A diagram being drawn, authored at its final size so that type is never rescaled.

    The axes spans the figure and its units are inches (or millimetres) from the bottom left corner, so a label of
    8 pt is 8 pt on the page. The figure is not registered with pyplot; pass it to ``pweza.save`` or show it in a
    notebook.

    Attributes:
        figure: The matplotlib figure.
        axes: The invisible axes that spans it.
        style: The style every shape follows.
        width: Figure width, in axes units.
        height: Figure height, in axes units.
        scale: Axes units in one inch: 1 for inches, 25.4 for millimetres.
    """

    figure: Figure
    axes: Axes
    style: Style
    width: float
    height: float
    scale: float = 1.0

    def block(
        self,
        box: tuple[float, float, float, float],
        text: str,
        *,
        role: str = "subject",
        fontsize: float | None = None,
        icon: str | None = None,
    ) -> None:
        """Draw a pale block with an accent bar and a wrapped label.

        Args:
            box: Left, bottom, width and height, in axes units.
            text: The label.
            role: ``"subject"``, ``"highlight"``, ``"support"`` or ``"grey"``.
            fontsize: Font size in points; the style's base size less two by default.
            icon: Name of a Bootstrap icon shown beside the label.
        """
        draw_block(self.axes, self.style, box, text, role=role, fontsize=fontsize, icon=icon, scale=self.scale)

    def card(self, box: tuple[float, float, float, float], *, role: str | None = None) -> None:
        """Draw a plain rounded panel, white with a hairline edge or a pale tint of a role.

        Args:
            box: Left, bottom, width and height, in axes units.
            role: Colour role of the tint; ``None`` for white.
        """
        draw_card(self.axes, self.style, box, role=role, scale=self.scale)

    def pill(self, box: tuple[float, float, float, float], text: str, *, role: str = "subject") -> None:
        """Draw a fully rounded outline with a short label.

        Args:
            box: Left, bottom, width and height, in axes units.
            text: The label.
            role: Colour role of the outline.
        """
        draw_pill(self.axes, self.style, box, text, role=role, scale=self.scale)

    def badge(self, centre: tuple[float, float], icon: str, *, role: str = "subject", filled: bool = True) -> None:
        """Draw a Bootstrap icon in a round badge.

        Args:
            centre: Centre, in axes units.
            icon: Name of a Bootstrap icon.
            role: Colour role of the disc or ring.
            filled: Whether the disc is solid.
        """
        draw_badge(self.axes, self.style, centre, icon, role=role, filled=filled, scale=self.scale)

    def arrow(
        self,
        points: list[tuple[float, float]],
        *,
        label: str | None = None,
        role: str | None = None,
        weight: float = ARROW_WEIGHT,
    ) -> None:
        """Draw a straight arrow, bending at right angles where it must turn.

        Args:
            points: Two or more ``(x, y)`` points, in axes units.
            label: Text above the first segment.
            role: Colour role; muted grey by default.
            weight: Line width in points; a heavy arrow shows a large quantity.
        """
        draw_arrow(self.axes, self.style, points, label=label, scale=self.scale, role=role, weight=weight)

    def curved_arrow(
        self, start: tuple[float, float], end: tuple[float, float], *, bend: float = 0.15, role: str | None = None
    ) -> None:
        """Draw a curved arrow with its head at the end.

        Args:
            start: Where the arrow leaves.
            end: Where the head points.
            bend: Curvature as a share of the distance.
            role: Colour role; muted grey by default.
        """
        draw_curved_arrow(self.axes, self.style, start, end, bend=bend, role=role)

    def bracket(self, start: tuple[float, float], end: tuple[float, float], *, role: str | None = None) -> None:
        """Draw a dimension line with a head at both ends.

        Args:
            start: One end.
            end: The other end.
            role: Colour role; muted grey by default.
        """
        draw_bracket(self.axes, self.style, start, end, role=role)

    def leader(self, anchor: tuple[float, float], target: tuple[float, float]) -> None:
        """Draw a thin line from a label to the mark it names.

        Args:
            anchor: The end at the label.
            target: The end at the mark.
        """
        draw_leader(self.axes, self.style, anchor, target)

    def line(
        self, start: tuple[float, float], end: tuple[float, float], *, dashed: bool = False, role: str | None = None
    ) -> None:
        """Draw a plain line, solid or dashed.

        Args:
            start: One end.
            end: The other end.
            dashed: Whether to draw it dashed.
            role: Colour role; muted grey by default.
        """
        draw_line(self.axes, self.style, start, end, dashed=dashed, role=role)

    def chip(self, centre: tuple[float, float], number: int) -> None:
        """Draw a numbered disc in the highlight colour.

        Args:
            centre: Centre, in axes units.
            number: The number shown.
        """
        draw_chip(self.axes, self.style, centre, number, scale=self.scale)

    def gradient(
        self,
        box: tuple[float, float, float, float],
        start: str,
        end: str,
        *,
        vertical: bool = True,
        zorder: int = 0,
    ) -> None:
        """Fill a rectangle with a gradient of thin vector bands.

        Args:
            box: Left, bottom, width and height, in axes units.
            start: Colour at the bottom or the left.
            end: Colour at the top or the right.
            vertical: Whether the colour changes upwards.
            zorder: Drawing order; cards are drawn at 1, so raise it to draw the gradient on a card.
        """
        draw_gradient(self.axes, box, start, end, vertical=vertical, zorder=zorder)

    def plot_area(
        self,
        box: tuple[float, float, float, float],
        *,
        xlim: tuple[float, float] = (0.0, 1.0),
        ylim: tuple[float, float] = (0.0, 1.0),
    ) -> PlotArea:
        """Place a small plot area with its own data coordinates.

        Args:
            box: Left, bottom, width and height of the area, in axes units.
            xlim: Data range along the bottom.
            ylim: Data range up the side.

        Returns:
            The area, on which to call ``frame``, ``line``, ``points`` and ``title``.
        """
        return PlotArea(self.axes, self.style, box, xlim, ylim, self.scale)

    def place(self, layout: Layout, *, origin: tuple[float, float] = (0.0, 0.0)) -> None:
        """Draw a computed layout, shifted to ``origin``, so several diagrams can share one canvas.

        A layout is measured in inches; it is converted to the canvas unit first.

        Args:
            layout: Blocks and arrows, for example from ``flow_layout``.
            origin: Lower left corner of the layout on the canvas, in axes units.
        """
        draw_layout(self.axes, self.style, layout.scaled(self.scale).moved(*origin), scale=self.scale)

    def header(
        self, title: str, subtitle: str = "", *, tag: str = "", position: tuple[float, float] | None = None
    ) -> None:
        """Write a bold title and an optional subtitle, at the top left unless a position is given.

        Args:
            title: The title, in sentence case.
            subtitle: One line saying what the diagram shows.
            tag: A panel tag such as ``"(a)"``.
            position: Left edge and baseline of the title, in axes units.
        """
        where = position or (0.05 * self.scale, self.height - 0.2 * self.scale)
        draw_header(self.axes, self.style, where, title, subtitle, tag, scale=self.scale)

    def crop(self, box: tuple[float, float, float, float], *, zoom: float = 1.0, drop_tags: bool = True) -> Figure:
        """Keep one panel of the figure, so that one call draws one panel and the document lays out subfigures.

        The figure keeps the scale of the full diagram, so type stays the size it was authored at. Labels that do
        not fit inside the box belong to a neighbouring panel and are removed; panel tags such as "(a)" are
        removed too, because the document supplies the subcaption. The canvas is changed in place, so draw the
        diagram again for the next panel.

        Args:
            box: Horizontal and vertical range ``(left, right, bottom, top)`` of the panel, in axes units.
            zoom: Factor by which the drawing is enlarged while the text keeps its size, so that a small sketch
                reaches the width at which a panel stays legible on a phone.
            drop_tags: Whether to remove panel tags such as ``(a) Title``.

        Returns:
            The cropped figure.

        Raises:
            ValueError: If the box has no width or no height.
        """
        left, right, bottom, top = box
        if right <= left or top <= bottom:
            raise ValueError(f"the panel {box} has no area; give (left, right, bottom, top) with right > left")
        if drop_tags:
            for label in [text for text in self.axes.texts if PANEL_TAG.match(text.get_text())]:
                label.remove()
        self.figure.set_size_inches(zoom * (right - left) / self.scale, zoom * (top - bottom) / self.scale)
        self.axes.set_xlim(left, right)
        self.axes.set_ylim(bottom, top)
        FigureCanvasAgg(self.figure)
        renderer = self.figure.canvas.get_renderer()  # ty: ignore[missing-attribute] - the Agg canvas has one
        margin = CROP_TOLERANCE * self.scale
        for label in list(self.axes.texts):
            extent = label.get_window_extent(renderer).transformed(self.axes.transData.inverted())
            if overhangs(extent.extents, box, margin):
                label.remove()
        return self.figure


def overhangs(extent: tuple[float, float, float, float], box: tuple[float, float, float, float], margin: float) -> bool:
    """Whether a label's extent reaches outside a panel by more than a margin.

    Args:
        extent: Left, bottom, right and top of the label, in axes units.
        box: Left, right, bottom and top of the panel, in axes units.
        margin: Overhang tolerated, in axes units.

    Returns:
        True when any side of the label lies outside the panel.

    Examples:
        >>> overhangs((0.0, 0.0, 2.0, 1.0), (0.0, 1.0, 0.0, 1.0), 0.1)
        True
        >>> overhangs((0.0, 0.0, 1.05, 1.0), (0.0, 1.0, 0.0, 1.0), 0.1)
        False
    """
    left, bottom, right, top = extent
    box_left, box_right, box_bottom, box_top = box
    outside_sideways = left < box_left - margin or right > box_right + margin
    outside_upright = bottom < box_bottom - margin or top > box_top + margin
    return outside_sideways or outside_upright


def canvas(
    width: float | None = None,
    height: float | None = None,
    *,
    size: str = "column",
    style: str | Style | None = None,
    unit: str = "in",
) -> Canvas:
    """Start a diagram on a blank canvas measured in inches or millimetres.

    Args:
        width: Width in ``unit``; taken from ``size`` when ``None``.
        height: Height in ``unit``; taken from ``size`` when ``None``.
        size: A named figure size, used for whichever of ``width`` and ``height`` is ``None``.
        style: A style or preset name; the current style when ``None``.
        unit: ``"in"`` or ``"mm"``. The data coordinates of the axes are in this unit, so a diagram written in
            millimetres, as a printed report draws them, draws unchanged.

    Returns:
        The canvas.

    Raises:
        ValueError: If ``unit`` is neither ``"in"`` nor ``"mm"``.

    Examples:
        >>> sheet = canvas(4, 2)
        >>> sheet.block((0.5, 0.5, 1.5, 0.8), "Features")
        >>> (sheet.width, sheet.height)
        (4, 2)
        >>> page = canvas(158, 60, unit="mm")
        >>> round(float(page.figure.get_size_inches()[0]), 2)
        6.22
    """
    if unit not in UNITS:
        raise ValueError(f"unit must be one of {', '.join(UNITS)}; got {unit!r}")
    scale = UNITS[unit]
    named_width, named_height = figure_size(size)
    look = current_style() if style is None else preset(style) if isinstance(style, str) else style
    figure_width = named_width * scale if width is None else width
    figure_height = named_height * scale if height is None else height
    figure = Figure(figsize=(figure_width / scale, figure_height / scale), facecolor=look.palette.background)
    axes = figure.add_axes((0, 0, 1, 1))
    axes.set_xlim(0, figure_width)
    axes.set_ylim(0, figure_height)
    axes.axis("off")
    return Canvas(figure, axes, look, figure_width, figure_height, scale)
