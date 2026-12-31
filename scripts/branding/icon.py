"""The pweza icon: an octopus whose four arms deliver a chart, a table, a diagram and a forecast line.

The cards share one palette, which is the message of the library: different outputs, one brand. The ``small``
detail keeps three larger cards so the icon stays legible under 64 pixels.
"""

from dataclasses import dataclass

from matplotlib.axes import Axes
from matplotlib.patches import Circle, PathPatch
from matplotlib.path import Path as OutlinePath
import numpy as np

from branding.shapes import CENTRE, MANTLE, arm_patch, draw_card

FULL_CARDS = [("bars", 23, 80, 26), ("table", 46, 96, 26), ("diagram", 74, 96, 26), ("line", 97, 80, 26)]
SMALL_CARDS = [("bars", 27, 85, 32), ("table", 60, 99, 32), ("line", 93, 85, 32)]


@dataclass(frozen=True)
class IconScheme:
    """The colours of one icon variant.

    Attributes:
        disc: The round background.
        body: The octopus: mantle and arms.
        tile: The cards.
        ink: The pictograms on the cards.
        highlight: The one highlighted point of the forecast card.
        eye: The white of the eyes.
        pupil: The pupils.
        edge: Outline of the cards, or ``"none"``.
    """

    disc: str
    body: str
    tile: str
    ink: str
    highlight: str
    eye: str
    pupil: str
    edge: str = "none"


def draw_icon(axes: Axes, scheme: IconScheme, detail: str = "full") -> None:
    """Draw the icon in the 120 by 120 box of ``axes``.

    Args:
        axes: Axes with limits 0..120 on both axes and y inverted.
        scheme: The colours.
        detail: ``"full"`` for four cards, ``"small"`` for three larger ones.

    Raises:
        ValueError: If ``detail`` is not ``"full"`` or ``"small"``.
    """
    if detail not in ("full", "small"):
        raise ValueError(f"detail must be 'full' or 'small', got {detail!r}")
    small = detail == "small"
    clip = Circle((CENTRE, CENTRE), 58, transform=axes.transData)
    axes.add_patch(Circle((CENTRE, CENTRE), 58, fc=scheme.disc, ec="none", zorder=0))
    scale, shift_y = (0.68 if small else 0.66), 3.0
    shift_x = CENTRE - CENTRE * scale
    cards = SMALL_CARDS if small else FULL_CARDS
    colours = {"tile": scheme.tile, "ink": scheme.ink, "highlight": scheme.highlight}
    for index, (kind, card_x, card_y, size) in enumerate(cards):
        spread = (index - (len(cards) - 1) / 2) / ((len(cards) - 1) / 2)
        arm = arm_patch(
            (CENTRE + spread * 10, 50), (card_x, card_y - size / 2 + 1), 13.0 if small else 11.5, scheme.body
        )
        arm.set_clip_path(clip)
        axes.add_patch(arm)
        draw_card(axes, (card_x, card_y), size, kind, colours, 3.2 if small else 2.6, scheme.edge)
    mantle = np.asarray(MANTLE.vertices) * scale + [shift_x, shift_y]
    axes.add_patch(PathPatch(OutlinePath(mantle, MANTLE.codes), fc=scheme.body, ec="none", zorder=3))
    eye_y = shift_y + CENTRE * scale + 1
    for eye_x in (CENTRE - 10, CENTRE + 10):
        axes.add_patch(Circle((eye_x, eye_y), 5.0 if small else 4.6, fc=scheme.eye, ec="none", zorder=5))
        axes.add_patch(Circle((eye_x + 1.0, eye_y - 0.9), 2.3, fc=scheme.pupil, ec="none", zorder=6))
