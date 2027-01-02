"""Text of a figure: every label starts with a capital letter, except names whose case is deliberate."""

from collections.abc import Sequence
import re


def capital(value: object) -> object:
    """``value`` with its first character upper-cased, when it is a string.

    Names whose case is deliberate, such as ``"t-SNE"`` or ``"fANOVA"`` (a lower-case letter followed by a
    capital, directly or after a hyphen), are left unchanged.

    Args:
        value: Any value; non-strings are returned unchanged.

    Returns:
        The capitalised string, or ``value``.

    Examples:
        >>> capital("hour of day"), capital("k"), capital(3), capital("t-SNE"), capital("fANOVA")
        ('Hour of day', 'K', 3, 't-SNE', 'fANOVA')
    """
    if not isinstance(value, str) or not value:
        return value
    deliberate = len(value) > 1 and value[0].islower() and (value[1].isupper() or hyphenated(value))
    return value if deliberate else value[0].upper() + value[1:]


LABEL_OFFSET = 3.0  # points between the last point of a line and its direct label
CHARACTER_WIDTH = 0.52  # average width of a character, as a share of the font size
AXIS_SHARE = 0.8  # share of the figure's width or height that the plot area takes


def title_fits(text: str, length: float, points: float) -> bool:
    """Whether an axis title is no longer than its axis.

    Args:
        text: The axis title.
        length: Length of the axis in inches.
        points: Font size of the title in points.

    Returns:
        True when the title, at an average character width, is no longer than the axis.

    Examples:
        >>> title_fits("Hour of day", 3.0, 11), title_fits("Mean absolute error of the day-ahead forecast", 1.5, 11)
        (True, False)
    """
    return len(text) * points * CHARACTER_WIDTH / 72 <= length


def crowded(labels: Sequence[str], length: float, points: float) -> bool:
    """Whether the names on an axis are too wide for their slots, so that they would run into each other.

    Args:
        labels: The names, one per slot.
        length: Length of the figure along the axis in inches.
        points: Font size of the names in points.

    Returns:
        True when the longest name is wider than one slot of the plotting area.

    Examples:
        >>> crowded(["Category number 1"] * 14, 3.9, 9), crowded(["A", "B", "C"], 3.9, 9)
        (True, False)
    """
    if not labels:
        return False
    widest = max(len(str(label)) for label in labels) * points * CHARACTER_WIDTH / 72
    return widest > length * AXIS_SHARE / len(labels)


MATH = re.compile(r"(\$[^$]+\$)")
TEX_ESCAPES = str.maketrans(
    {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
        "\u2014": "---",
        "\u2013": "--",
        "\u2212": "$-$",
        "\u00d7": r"$\times$",
        "\u2248": r"$\approx$",
        "\u2265": r"$\geq$",
        "\u2264": r"$\leq$",
    }
)


def tex_safe(text: str) -> str:
    r"""Escape text that came from data so that LaTeX prints it as written.

    Math between a pair of dollar signs is taken to be the author's and kept; the text round it is escaped.

    Args:
        text: The text.

    Returns:
        The text with ``_``, ``%``, ``&``, ``#``, braces and the like escaped.

    Examples:
        >>> tex_safe("net_load 50% of peak"), tex_safe("$\\hat{y}$ of net_load")
        ('net\\_load 50\\% of peak', '$\\hat{y}$ of net\\_load')
    """
    parts = MATH.split(text)
    return "".join(part if position % 2 else part.translate(TEX_ESCAPES) for position, part in enumerate(parts))


def hyphenated(text: str) -> bool:
    """Whether ``text`` continues its first letter with a hyphen and a capital, as in ``"t-SNE"``.

    Args:
        text: Any string.

    Returns:
        True for names such as ``"t-SNE"``.

    Examples:
        >>> hyphenated("t-SNE"), hyphenated("t-test")
        (True, False)
    """
    return len(text) > 2 and text[1] == "-" and text[2].isupper()
