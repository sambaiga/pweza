"""Measuring text, so that a label can be set to fill a given width."""

from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath

from pweza.diagrams.layout import POINTS_PER_INCH
from pweza.engines.pyplot import installed_families
from pweza.style import Style
from pweza.typefaces import EMPHASIS_WEIGHT

REFERENCE_SIZE = 100.0  # points at which the text is measured, then scaled


def fit_size(text: str, width: float, style: Style, *, bold: bool = False, scale: float = 1.0) -> float:
    """The font size in points at which the ink of ``text`` is exactly ``width`` wide, in the style's font.

    The width is that of the glyph outlines. A text drawn on screen also includes the space beside the first and last
    glyph and is hinted, so it measures a few percent more.

    Args:
        text: The string to set.
        width: The width to fill, in axes units.
        style: The style whose font is measured.
        bold: Whether the text is bold.
        scale: Axes units in one inch.

    Returns:
        The size in points.

    Raises:
        ValueError: If the text is empty or ``width`` is not positive.

    Examples:
        >>> from pweza.style import STANDARD_STYLE
        >>> round(float(fit_size("Title", 4.0, STANDARD_STYLE) / fit_size("Title", 2.0, STANDARD_STYLE)), 3)
        2.0
    """
    if not text.strip():
        raise ValueError("cannot fit an empty text")
    if width <= 0:
        raise ValueError("the width must be positive")
    font = FontProperties(family=installed_families(style), weight=EMPHASIS_WEIGHT if bold else "normal")
    extent = TextPath((0, 0), text, size=REFERENCE_SIZE, prop=font).get_extents().width
    inches = width / scale
    return REFERENCE_SIZE * inches / (extent / POINTS_PER_INCH)
