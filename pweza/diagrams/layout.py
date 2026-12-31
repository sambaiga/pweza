"""Layout arithmetic of a diagram, in inches: how text wraps into a block and how blocks share a row."""

import textwrap

CHARACTER_WIDTH = 0.56  # average width of a character as a share of the font size, for sans-serif text
POINTS_PER_INCH = 72
LINE_SPACING = 1.2
BLOCK_PADDING = 0.12  # inches kept free on each side of a block's text
MILLIMETRES_PER_INCH = 25.4


def characters_per_line(width: float, fontsize: float) -> int:
    """How many characters of a font size fit in a block of a given width.

    Args:
        width: Block width, inches.
        fontsize: Font size, points.

    Returns:
        The count, at least 4.

    Examples:
        >>> characters_per_line(1.2, 8)
        15
    """
    usable = width - 2 * BLOCK_PADDING
    return max(4, int(usable / (CHARACTER_WIDTH * fontsize / POINTS_PER_INCH)))


def wrap_text(text: str, width: float, fontsize: float) -> str:
    r"""Break a label into lines that fit a block; existing line breaks are kept.

    Args:
        text: The label.
        width: Block width, inches.
        fontsize: Font size, points.

    Returns:
        The label with line breaks.

    Examples:
        >>> wrap_text("Quantile regression forest", 1.0, 8)
        'Quantile\nregression\nforest'
    """
    limit = characters_per_line(width, fontsize)
    lines = [textwrap.fill(part, limit, break_long_words=False) for part in text.split("\n")]
    return "\n".join(lines)


def text_height(text: str, fontsize: float) -> float:
    r"""The height in inches of a label of one or more lines.

    Args:
        text: The label, with its line breaks.
        fontsize: Font size, points.

    Returns:
        The height, inches.

    Examples:
        >>> round(text_height("a\nb", 10), 3)
        0.333
    """
    lines = text.count("\n") + 1
    return lines * fontsize * LINE_SPACING / POINTS_PER_INCH


def share_row(total: float, count: int, gap: float, margin: float) -> tuple[float, list[float]]:
    """Divide a row into equal blocks separated by gaps.

    Args:
        total: Width of the row, inches.
        count: Number of blocks.
        gap: Space between neighbours, inches.
        margin: Space at each end, inches.

    Returns:
        The block width and the left edge of each block.

    Raises:
        ValueError: If the blocks would have no width.

    Examples:
        >>> share_row(5.0, 3, 0.5, 0.0)
        (1.3333333333333333, [0.0, 1.8333333333333333, 3.6666666666666665])
    """
    width = (total - 2 * margin - (count - 1) * gap) / count
    if width <= 0:
        raise ValueError(f"{count} blocks do not fit in {total} inches; use fewer steps or a larger size")
    return width, [margin + i * (width + gap) for i in range(count)]


def millimetres_to_inches(value: float) -> float:
    """Convert a length from millimetres to inches.

    Args:
        value: Length in millimetres.

    Returns:
        The length in inches.

    Examples:
        >>> millimetres_to_inches(25.4)
        1.0
    """
    return value / MILLIMETRES_PER_INCH


def inches_to_millimetres(value: float) -> float:
    """Convert a length from inches to millimetres.

    Args:
        value: Length in inches.

    Returns:
        The length in millimetres.

    Examples:
        >>> inches_to_millimetres(1.0)
        25.4
    """
    return value * MILLIMETRES_PER_INCH
