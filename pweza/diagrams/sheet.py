"""The canvas of a diagram: one figure, one axes in inches, and the shapes drawn on it."""

from dataclasses import dataclass

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from pweza.diagrams.components import Layout
from pweza.diagrams.shapes import draw_arrow, draw_block, draw_chip, draw_header, draw_layout
from pweza.settings import current_style
from pweza.sizes import figure_size
from pweza.style import Style, preset


@dataclass(frozen=True)
class Canvas:
    """A diagram being drawn, authored at its final size so that type is never rescaled.

    The axes spans the figure and its units are inches from the bottom left corner, so a label of 8 pt is 8 pt on
    the page. The figure is not registered with pyplot; pass it to ``pweza.save`` or show it in a notebook.

    Attributes:
        figure: The matplotlib figure.
        axes: The invisible axes that spans it.
        style: The style every shape follows.
        width: Figure width, inches.
        height: Figure height, inches.
    """

    figure: Figure
    axes: Axes
    style: Style
    width: float
    height: float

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
            box: Left, bottom, width and height, inches.
            text: The label.
            role: ``"subject"``, ``"highlight"``, ``"support"`` or ``"grey"``.
            fontsize: Font size in points; the style's base size less two by default.
            icon: Name of a Bootstrap icon shown beside the label.
        """
        draw_block(self.axes, self.style, box, text, role=role, fontsize=fontsize, icon=icon)

    def arrow(self, points: list[tuple[float, float]], *, label: str | None = None) -> None:
        """Draw a thin straight arrow, bending at right angles where it must turn.

        Args:
            points: Two or more ``(x, y)`` points, inches.
            label: Text above the first segment.
        """
        draw_arrow(self.axes, self.style, points, label=label)

    def chip(self, centre: tuple[float, float], number: int) -> None:
        """Draw a numbered disc in the highlight colour.

        Args:
            centre: Centre, inches.
            number: The number shown.
        """
        draw_chip(self.axes, self.style, centre, number)

    def place(self, layout: Layout, *, origin: tuple[float, float] = (0.0, 0.0)) -> None:
        """Draw a computed layout, shifted to ``origin``, so several diagrams can share one canvas.

        Args:
            layout: Blocks and arrows, for example from ``flow_layout``.
            origin: Lower left corner of the layout on the canvas, inches.
        """
        draw_layout(self.axes, self.style, layout.moved(*origin))

    def header(
        self, title: str, subtitle: str = "", *, tag: str = "", position: tuple[float, float] | None = None
    ) -> None:
        """Write a bold title and an optional subtitle, at the top left unless a position is given.

        Args:
            title: The title, in sentence case.
            subtitle: One line saying what the diagram shows.
            tag: A panel tag such as ``"(a)"``.
            position: Left edge and baseline of the title, inches.
        """
        draw_header(self.axes, self.style, position or (0.05, self.height - 0.2), title, subtitle, tag)


def canvas(
    width: float | None = None, height: float | None = None, *, size: str = "column", style: str | Style | None = None
) -> Canvas:
    """Start a diagram on a blank canvas measured in inches.

    Args:
        width: Width in inches; taken from ``size`` when ``None``.
        height: Height in inches; taken from ``size`` when ``None``.
        size: A named figure size, used for whichever of ``width`` and ``height`` is ``None``.
        style: A style or preset name; the current style when ``None``.

    Returns:
        The canvas.

    Examples:
        >>> sheet = canvas(4, 2)
        >>> sheet.block((0.5, 0.5, 1.5, 0.8), "Features")
        >>> (sheet.width, sheet.height)
        (4, 2)
    """
    named_width, named_height = figure_size(size)
    look = current_style() if style is None else preset(style) if isinstance(style, str) else style
    figure_width = named_width if width is None else width
    figure_height = named_height if height is None else height
    figure = Figure(figsize=(figure_width, figure_height), facecolor=look.palette.background)
    axes = figure.add_axes((0, 0, 1, 1))
    axes.set_xlim(0, figure_width)
    axes.set_ylim(0, figure_height)
    axes.axis("off")
    return Canvas(figure, axes, look, figure_width, figure_height)
