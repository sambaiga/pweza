"""A small plot area inside a diagram: axis lines, a map from data to canvas, lines and points drawn through it.

This is the unit of every sketch in a concept diagram (a load curve in a card, a distribution in a panel): the
diagram places the area in canvas units and draws data in the area's own coordinates.
"""

from dataclasses import dataclass

from matplotlib.axes import Axes
import numpy as np
from numpy.typing import ArrayLike, NDArray

from pweza.diagrams.shapes import role_colour
from pweza.engines.pyplot import installed_families
from pweza.style import Style
from pweza.typefaces import EMPHASIS_WEIGHT

AXIS_WIDTH = 0.7
LINE_WIDTH_SCALE = 1.3  # data lines are drawn this many times thicker than the style's base line
POINT_AREA = 9.0  # marker area in points squared, large enough for a single highlighted mark
LABEL_DROP = 0.26  # distance of the horizontal axis title below the axis, inches
LABEL_SIDE = 0.2  # distance of the vertical axis title left of the axis, inches
TITLE_RISE = 0.3  # distance of a panel tag above the frame, inches
NOTE_RISE = 0.13  # distance of the note below the panel tag, inches


@dataclass(frozen=True, slots=True)
class PlotArea:
    """A rectangle of the canvas with left and bottom axis lines and its own data coordinates.

    Attributes:
        axes: The canvas axes the area is drawn on.
        style: The style to draw.
        box: Left, bottom, width and height of the area, in axes units.
        xlim: Data range along the bottom.
        ylim: Data range up the side.
        scale: Axes units in one inch.
    """

    axes: Axes
    style: Style
    box: tuple[float, float, float, float]
    xlim: tuple[float, float] = (0.0, 1.0)
    ylim: tuple[float, float] = (0.0, 1.0)
    scale: float = 1.0

    def __post_init__(self) -> None:
        """Check that both data ranges have a width.

        Raises:
            ValueError: If ``xlim`` or ``ylim`` has equal ends, which would make the map divide by zero.
        """
        if self.xlim[0] == self.xlim[1] or self.ylim[0] == self.ylim[1]:
            raise ValueError(f"a plot area needs a range with width, got xlim={self.xlim} and ylim={self.ylim}")

    def map(self, xs: ArrayLike, ys: ArrayLike) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
        """Convert data coordinates to axes units.

        Args:
            xs: Horizontal data values.
            ys: Vertical data values.

        Returns:
            The horizontal and vertical positions on the canvas.

        Examples:
            >>> from pweza.style import STANDARD_STYLE
            >>> area = PlotArea(None, STANDARD_STYLE, (1.0, 2.0, 4.0, 2.0), (0.0, 10.0), (0.0, 1.0))
            >>> [values.tolist() for values in area.map([0, 5, 10], [0, 0.5, 1])]
            [[1.0, 3.0, 5.0], [2.0, 3.0, 4.0]]
        """
        left, bottom, width, height = self.box
        horizontal = left + (np.asarray(xs, dtype=float) - self.xlim[0]) / (self.xlim[1] - self.xlim[0]) * width
        vertical = bottom + (np.asarray(ys, dtype=float) - self.ylim[0]) / (self.ylim[1] - self.ylim[0]) * height
        return horizontal, vertical

    def frame(self, xlabel: str = "", ylabel: str = "") -> None:
        """Draw the left and bottom axis lines and, if given, their titles.

        Args:
            xlabel: Title under the bottom axis.
            ylabel: Title beside the left axis, rotated.
        """
        left, bottom, width, height = self.box
        colour = self.style.palette.grey_dark
        self.axes.plot([left, left], [bottom, bottom + height], color=colour, linewidth=AXIS_WIDTH, zorder=2)
        self.axes.plot([left, left + width], [bottom, bottom], color=colour, linewidth=AXIS_WIDTH, zorder=2)
        families = installed_families(self.style)
        if xlabel:
            self.axes.text(
                left + width / 2,
                bottom - LABEL_DROP * self.scale,
                xlabel,
                fontsize=self.style.base_size - 3,
                fontfamily=families,
                color=colour,
                ha="center",
                va="center",
            )
        if ylabel:
            self.axes.text(
                left - LABEL_SIDE * self.scale,
                bottom + height / 2,
                ylabel,
                fontsize=self.style.base_size - 3,
                fontfamily=families,
                color=colour,
                rotation=90,
                ha="center",
                va="center",
            )

    def line(self, xs: ArrayLike, ys: ArrayLike, *, role: str = "subject", width: float | None = None) -> None:
        """Draw a line through data points.

        Args:
            xs: Horizontal data values.
            ys: Vertical data values.
            role: Colour role of the line.
            width: Line width in points; the style's base line times 1.3 by default.
        """
        horizontal, vertical = self.map(xs, ys)
        self.axes.plot(
            horizontal,
            vertical,
            color=role_colour(self.style, role),
            linewidth=width or self.style.line_width * LINE_WIDTH_SCALE,
            solid_capstyle="round",
            zorder=3,
        )

    def points(self, xs: ArrayLike, ys: ArrayLike, *, role: str = "subject", size: float = POINT_AREA) -> None:
        """Draw points at data coordinates.

        Args:
            xs: Horizontal data values.
            ys: Vertical data values.
            role: Colour role of the points.
            size: Marker area in points squared.
        """
        horizontal, vertical = self.map(xs, ys)
        self.axes.scatter(horizontal, vertical, s=size, color=role_colour(self.style, role), linewidths=0, zorder=3)

    def title(self, tag: str, note: str = "") -> None:
        """Write a bold tag above the frame and, if given, a grey one-line note under the tag.

        Args:
            tag: The tag, such as ``"(a) Load profile"``.
            note: One line saying what the panel shows.
        """
        left, bottom, _, height = self.box
        top = bottom + height
        families = installed_families(self.style)
        self.axes.text(
            left,
            top + TITLE_RISE * self.scale,
            tag,
            fontsize=self.style.base_size - 1,
            fontfamily=families,
            fontweight=EMPHASIS_WEIGHT,
            color=self.style.palette.ink,
            ha="left",
            va="center",
        )
        if note:
            self.axes.text(
                left,
                top + NOTE_RISE * self.scale,
                note,
                fontsize=self.style.base_size - 3,
                fontfamily=families,
                color=self.style.palette.grey_dark,
                ha="left",
                va="center",
            )
