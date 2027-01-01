"""Text of a diagram: labels in a tone, sized relative to the style, drawn at an anchor."""

from matplotlib.axes import Axes

from pweza.engines.pyplot import installed_families
from pweza.style import Style
from pweza.typefaces import EMPHASIS_WEIGHT

TONES = ("ink", "muted", "subject", "highlight")


def tone_colour(style: Style, tone: str) -> str:
    """The colour of a text tone, chosen so that the text stays readable on a white background.

    Args:
        style: The style whose palette to read.
        tone: ``"ink"``, ``"muted"``, ``"subject"`` or ``"highlight"``.

    Returns:
        The colour; the highlight tone uses the darker shade of the highlight.

    Raises:
        ValueError: If ``tone`` is not a text tone.

    Examples:
        >>> from pweza.style import STANDARD_STYLE
        >>> tone_colour(STANDARD_STYLE, "muted") == STANDARD_STYLE.palette.grey_dark
        True
    """
    palette = style.palette
    colours = {
        "ink": palette.ink,
        "muted": palette.grey_dark,
        "subject": palette.subject,
        "highlight": palette.highlight_dark,
    }
    if tone not in colours:
        raise ValueError(f"unknown text tone {tone!r}; choose one of {', '.join(TONES)}")
    return colours[tone]


def draw_label(
    axes: Axes,
    style: Style,
    position: tuple[float, float],
    text: str,
    *,
    tone: str = "ink",
    size: float = -2.0,
    bold: bool = False,
    align: str = "left",
    valign: str = "center",
) -> None:
    """Write a piece of text at an anchor, in a tone, at a size relative to the style's base size.

    Args:
        axes: The canvas axes.
        style: The style to draw.
        position: Anchor of the text, in axes units.
        text: The text; a newline starts a new line.
        tone: ``"ink"``, ``"muted"``, ``"subject"`` or ``"highlight"``.
        size: Font size relative to the base size, in points; negative is smaller.
        bold: Whether the text is bold.
        align: ``"left"``, ``"center"`` or ``"right"`` of the anchor.
        valign: ``"center"``, ``"top"``, ``"bottom"`` or ``"baseline"`` of the anchor.

    Raises:
        ValueError: If ``tone`` is not a text tone.
    """
    axes.text(
        position[0],
        position[1],
        text,
        fontsize=style.base_size + size,
        fontfamily=installed_families(style),
        fontweight=EMPHASIS_WEIGHT if bold else "normal",
        color=tone_colour(style, tone),
        ha=align,
        va=valign,
        linespacing=1.25,
        zorder=5,
    )
