"""Bootstrap Icons as text glyphs, looked up by the name on icons.getbootstrap.com.

The font is Bootstrap Icons 1.13.1 (MIT licence, shipped in ``assets`` with its notice). Glyphs are found through
the font's character map, so every Bootstrap icon is available without a table of codepoints, and nothing is
registered with matplotlib's global font manager.
"""

from difflib import get_close_matches
from functools import cache
from pathlib import Path

from matplotlib.axes import Axes
from matplotlib.font_manager import FontProperties
from matplotlib.ft2font import FT2Font

ICON_FONT = Path(__file__).parent / "assets" / "bootstrap-icons.ttf"
SUGGESTIONS = 3


@cache
def codepoints() -> dict[str, int]:
    """The codepoint of every icon in the font, by icon name.

    Returns:
        Icon name to codepoint.
    """
    font = FT2Font(str(ICON_FONT))
    return {font.get_glyph_name(index): code for code, index in font.get_charmap().items()}


def icon_names() -> list[str]:
    """The names of all icons in the font, sorted.

    Returns:
        The names.

    Examples:
        >>> "house-fill" in icon_names()
        True
    """
    return sorted(codepoints())


def icon(name: str) -> str:
    """The character that draws a Bootstrap icon when set in ``icon_font``.

    Args:
        name: Icon name as on icons.getbootstrap.com, for example ``"house-fill"``.

    Returns:
        A one-character string.

    Raises:
        KeyError: If the font has no icon of that name; the message suggests close names.

    Examples:
        >>> len(icon("lightning-charge-fill"))
        1
    """
    table = codepoints()
    if name not in table:
        close = get_close_matches(name, table, n=SUGGESTIONS)
        hint = f"; did you mean {', '.join(close)}?" if close else ""
        raise KeyError(f"no Bootstrap icon named {name!r}{hint}")
    return chr(table[name])


def icon_font(size: float) -> FontProperties:
    """Font properties that draw icon glyphs at a size in points.

    Args:
        size: Size in points.

    Returns:
        The font properties.

    Examples:
        >>> icon_font(12).get_size()
        12.0
    """
    return FontProperties(fname=str(ICON_FONT), size=size)


def draw_icon(axes: Axes, centre: tuple[float, float], name: str, size: float, colour: str, *, zorder: int = 5) -> None:
    """Draw a Bootstrap icon centred on a point of any axes.

    Args:
        axes: The axes to draw on.
        centre: Centre of the icon, in the axes' data units.
        name: Icon name.
        size: Size in points.
        colour: Colour of the glyph.
        zorder: Drawing order.

    Raises:
        KeyError: If the font has no icon of that name.
    """
    axes.text(
        centre[0],
        centre[1],
        icon(name),
        fontproperties=icon_font(size),
        color=colour,
        ha="center",
        va="center",
        zorder=zorder,
    )
