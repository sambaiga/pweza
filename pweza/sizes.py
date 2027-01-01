"""Figure sizes by the page they are made for, and the plotting area a chart keeps inside them.

A size fixes the width of the figure and the type scale for it. The height follows from the aspect of the plotting
area and the room that titles, ticks and a legend take, so a chart keeps the same shape of plot at every size.
"""

from dataclasses import dataclass

from pweza.choices import SIZE_NAMES
from pweza.errors import UnknownChoiceError
from pweza.style import Style

TEXT_WIDTH = 6.30  # inches: one text column of a printed report
GOLDEN = 0.618
FRACTIONS: dict[str, float] = {"column": 1.0, "two_thirds": 0.66, "half": 0.49, "third": 0.32}
SIZES: dict[str, tuple[float, float]] = {
    **{
        name: (round(TEXT_WIDTH * share, 2), round(TEXT_WIDTH * share * GOLDEN, 2)) for name, share in FRACTIONS.items()
    },
    "slide": (10.0, 5.0),  # a presentation slide body
    "phone": (3.90, 3.20),  # a 390 px wide screen, where labels must stay legible
}
#: Type is set at the printed size of a page, so a figure shown larger or nearer gets larger type.
TYPE_SCALE: dict[str, float] = {"slide": round(10.0 / TEXT_WIDTH, 2), "phone": 1.15}
#: Room outside the plotting area, in units of the label size: left of the axis, right of it, under it.
LEFT_ROOM, RIGHT_ROOM, BOTTOM_ROOM = 4.2, 1.0, 3.4
#: Room for a one-row legend under the axis title, in units of the note size, and above the plot for a title.
LEGEND_ROOM, TITLE_ROOM, TOP_ROOM = 3.0, 1.9, 0.8
SUBTITLE_ROOM, SOURCE_ROOM = 1.7, 2.3  # in type heights of the label size and the note size
POINTS_PER_INCH = 72.0
#: Width of one character of a row name, and the gap to the axis, in units of the label size.
ROW_CHARACTER_WIDTH, ROW_GAP = 0.56, 0.9


@dataclass(frozen=True, slots=True)
class Panel:
    """The size of a figure and where its plotting area sits.

    Attributes:
        width: Figure width in inches.
        height: Figure height in inches.
        left: Share of the width to the left of the plotting area.
        right: Share of the width to its right.
        bottom: Share of the height under it.
        top: Share of the height above it.
    """

    width: float
    height: float
    left: float
    right: float
    bottom: float
    top: float

    @property
    def aspect(self) -> float:
        """Width over height of the plotting area."""
        return self.width * (1 - self.left - self.right) / (self.height * (1 - self.bottom - self.top))


def figure_size(name: str) -> tuple[float, float]:
    """The width and height in inches of a named size, with the golden-ratio height of a blank page.

    Args:
        name: ``"column"``, ``"two_thirds"``, ``"half"``, ``"third"``, ``"slide"`` or ``"phone"``.

    Returns:
        Width and height in inches.

    Raises:
        UnknownChoiceError: If ``name`` is not a size.

    Examples:
        >>> figure_size("column")
        (6.3, 3.89)
    """
    if name not in SIZES:
        raise UnknownChoiceError("size", name, SIZE_NAMES)
    return SIZES[name]


def type_scale(name: str) -> float:
    """The factor by which a size enlarges the type of a style.

    Args:
        name: A size name.

    Returns:
        1 for a page size, more for a slide or a phone.

    Raises:
        UnknownChoiceError: If ``name`` is not a size.

    Examples:
        >>> type_scale("half"), type_scale("slide")
        (1.0, 1.59)
    """
    figure_size(name)
    return TYPE_SCALE.get(name, 1.0)


def panel(
    size: str | float,
    style: Style,
    *,
    aspect: float,
    legend: bool = False,
    title: bool = False,
    plot_height: float | None = None,
    row_characters: int = 0,
    subtitle: bool = False,
    source: bool = False,
) -> Panel:
    """The figure size that gives a plotting area of a chosen shape.

    The plot is what the reader reads, so its shape is fixed and the figure grows around it by the room that tick
    labels, axis titles, a legend row and a title need at the style's type sizes.

    Args:
        size: A size name, or a fraction of the text width between 0 and 1.
        style: The style, whose type sizes give the room outside the plot.
        aspect: Width over height of the plotting area.
        legend: Leave room for a one-row legend under the axis title.
        title: Leave room for a title above the plot.
        plot_height: Height of the plotting area in inches, which replaces ``aspect`` for a chart whose height
            follows its rows.
        row_characters: Length of the longest row name written left of the axis; the left margin grows to hold it.
        subtitle: Leave room for a line under the title.
        source: Leave room for a source line under the axis title.

    Returns:
        The figure size and the margins of the plotting area.

    Raises:
        UnknownChoiceError: If ``size`` is a name that is not a size.
        ValueError: If ``aspect``, a fraction or ``plot_height`` is not positive, or a fraction is above 1.

    Examples:
        >>> from pweza.style import OCEAN_STYLE
        >>> panel("half", OCEAN_STYLE, aspect=2.0).width
        3.09
    """
    if isinstance(size, str):
        width = figure_size(size)[0] if size not in FRACTIONS else round(TEXT_WIDTH * FRACTIONS[size], 2)
        scale = type_scale(size)
    else:
        if not 0 < size <= 1:
            raise ValueError(f"a size given as a fraction must be in (0, 1], got {size}")
        width, scale = round(TEXT_WIDTH * size, 2), 1.0
    if aspect <= 0 or (plot_height is not None and plot_height <= 0):
        raise ValueError("the aspect and the plot height must be positive")
    sized = style.scaled(scale)
    left = sized.label_size * max(LEFT_ROOM, row_characters * ROW_CHARACTER_WIDTH + ROW_GAP) / POINTS_PER_INCH
    right = sized.label_size * RIGHT_ROOM / POINTS_PER_INCH
    bottom = (
        sized.label_size * BOTTOM_ROOM / POINTS_PER_INCH
        + (sized.note_size * LEGEND_ROOM / POINTS_PER_INCH if legend else 0)
        + (sized.note_size * SOURCE_ROOM / POINTS_PER_INCH if source else 0)
    )
    top = sized.title_size * TITLE_ROOM / POINTS_PER_INCH if title else sized.label_size * TOP_ROOM / POINTS_PER_INCH
    top += sized.label_size * SUBTITLE_ROOM / POINTS_PER_INCH if subtitle else 0
    plot_width = width - left - right
    height_of_plot = plot_height if plot_height is not None else plot_width / aspect
    height = height_of_plot + bottom + top
    return Panel(width, height, left / width, right / width, bottom / height, top / height)
