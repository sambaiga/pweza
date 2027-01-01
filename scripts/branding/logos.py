"""The pweza logo files: the mark, the wordmark and the tagline, in light, dark, stacked and one-colour forms."""

from pathlib import Path

from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties

from branding.icon import MarkScheme, draw_mark
from branding.shapes import BOX, points_per_unit
from pweza.colour import darken_to_contrast
from pweza.palette import PWEZA

FONTS = Path(__file__).resolve().parents[2] / "assets" / "fonts"
WORDMARK_FONT = FontProperties(fname=str(FONTS / "Poppins-SemiBold.ttf"))
TAGLINE_FONT = FontProperties(fname=str(FONTS / "Inter-Regular.otf"))
TAGLINE = "figures, tables and diagrams in one brand"
WHITE = "#FFFFFF"
BRIGHT = "#4ABCBC"  # the subject colour on a dark background
SLATE_ON_DARK = "#94A3B8"
SLATE = darken_to_contrast("#64748B", WHITE, 4.5)

#: The mark for light pages: a primary badge with a white letter.
ON_LIGHT = MarkScheme(badge=PWEZA.subject, letter=WHITE, eye=PWEZA.highlight)
#: The mark for dark pages: a bright badge with an ink letter.
ON_DARK = MarkScheme(badge=BRIGHT, letter=PWEZA.ink, eye=PWEZA.highlight)
#: One-colour marks: the letter alone, with the eye cut out of the bowl.
MONO_INK = MarkScheme(badge="none", letter=PWEZA.ink, eye=PWEZA.ink)
MONO_WHITE = MarkScheme(badge="none", letter=WHITE, eye=WHITE)

LOCKUP_WIDTH, LOCKUP_HEIGHT, INCHES_PER_UNIT = 560, 132, 0.02


def icon_figure(scheme: MarkScheme, detail: str = "full", pixels: float | None = None) -> Figure:
    """A square figure holding the mark on a transparent background.

    Args:
        scheme: The icon colours.
        detail: ``"full"`` or ``"small"``.
        pixels: Edge length in pixels at 100 dpi; 1.2 inches when omitted.

    Returns:
        The figure.
    """
    inches = 1.2 if pixels is None else pixels / 100
    figure = Figure(figsize=(inches, inches), dpi=100)
    axes = figure.add_axes((0, 0, 1, 1))
    prepare_axes(axes, BOX, BOX)
    draw_mark(axes, scheme, detail)
    figure.patch.set_alpha(0)
    return figure


def prepare_axes(axes: Axes, width: float, height: float) -> None:
    """Give axes drawing-unit limits, y downwards, and no frame.

    Args:
        axes: The axes to set up.
        width: Width in drawing units.
        height: Height in drawing units.
    """
    axes.set_xlim(0, width)
    axes.set_ylim(height, 0)
    axes.axis("off")


def lockup(dark: bool) -> Figure:
    """The horizontal logo: mark, wordmark and tagline.

    Args:
        dark: True for the version drawn on a dark page, with a bright badge and light text.

    Returns:
        The figure, with a transparent background.
    """
    figure = Figure(figsize=(LOCKUP_WIDTH * INCHES_PER_UNIT, LOCKUP_HEIGHT * INCHES_PER_UNIT))
    badge_share = LOCKUP_HEIGHT / LOCKUP_WIDTH
    badge = figure.add_axes((0, 0, badge_share, 1))
    prepare_axes(badge, BOX, BOX)
    draw_mark(badge, ON_DARK if dark else ON_LIGHT)
    words = figure.add_axes((badge_share, 0, 1 - badge_share, 1))
    text_width = LOCKUP_WIDTH - LOCKUP_HEIGHT
    prepare_axes(words, text_width, LOCKUP_HEIGHT)
    unit = points_per_unit(words)
    words.text(
        14,
        74,
        "pweza",
        fontproperties=WORDMARK_FONT,
        fontsize=58 * unit,
        color=WHITE if dark else PWEZA.ink,
        va="baseline",
    )
    words.text(
        16,
        112,
        TAGLINE,
        fontproperties=TAGLINE_FONT,
        fontsize=13.5 * unit,
        color=SLATE_ON_DARK if dark else SLATE,
        va="baseline",
    )
    figure.patch.set_alpha(0)
    return figure


def social_card() -> Figure:
    """The 1200 by 630 pixel card shown when a link to the project is shared.

    Returns:
        The figure, on the dark brand background.
    """
    figure = Figure(figsize=(12, 6.3), dpi=100, facecolor=PWEZA.ink)
    badge = figure.add_axes((0.08, 0.32, 0.28, 0.5334))
    prepare_axes(badge, BOX, BOX)
    draw_mark(badge, ON_DARK)
    figure.text(0.40, 0.55, "pweza", fontproperties=WORDMARK_FONT, fontsize=96, color=WHITE, va="baseline")
    figure.text(0.405, 0.38, TAGLINE, fontproperties=TAGLINE_FONT, fontsize=24, color=SLATE_ON_DARK, va="baseline")
    figure.text(
        0.405,
        0.30,
        "lets-plot  ·  plotnine  ·  matplotlib",
        fontproperties=TAGLINE_FONT,
        fontsize=20,
        color=BRIGHT,
        va="baseline",
    )
    return figure


def stacked(dark: bool) -> Figure:
    """The vertical logo for narrow spaces: mark above the wordmark and the tagline.

    Args:
        dark: True for the version drawn on a dark page.

    Returns:
        The figure, with a transparent background.
    """
    width, height = 360, 340
    figure = Figure(figsize=(width * INCHES_PER_UNIT, height * INCHES_PER_UNIT))
    mark = figure.add_axes(((width - 190) / 2 / width, 1 - 190 / height, 190 / width, 190 / height))
    prepare_axes(mark, BOX, BOX)
    draw_mark(mark, ON_DARK if dark else ON_LIGHT)
    words = figure.add_axes((0, 0, 1, (height - 190) / height))
    prepare_axes(words, width, height - 190)
    unit = points_per_unit(words)
    words.text(
        width / 2,
        78,
        "pweza",
        fontproperties=WORDMARK_FONT,
        fontsize=62 * unit,
        color=WHITE if dark else PWEZA.ink,
        va="baseline",
        ha="center",
    )
    words.text(
        width / 2,
        122,
        TAGLINE,
        fontproperties=TAGLINE_FONT,
        fontsize=13.5 * unit,
        color=SLATE_ON_DARK if dark else SLATE,
        va="baseline",
        ha="center",
    )
    figure.patch.set_alpha(0)
    return figure
