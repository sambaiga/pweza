"""The pweza mark: a rounded badge holding a letter p that is also an octopus.

The bowl of the p is the head, with one orange eye, the only highlight in the mark; the stem runs into a curled arm.
The ``small`` detail thickens every stroke so the mark stays legible from 16 pixels.
"""

from dataclasses import dataclass

from matplotlib.axes import Axes
from matplotlib.patches import Circle, FancyBboxPatch, PathPatch, Polygon
from matplotlib.path import Path as OutlinePath
import numpy as np

from branding.shapes import bezier, tapered

BADGE_MARGIN, BADGE_SIZE, BADGE_RADIUS = 4, 112, 28


@dataclass(frozen=True)
class Proportions:
    """The measures of the mark at one level of detail, in drawing units.

    Attributes:
        head: Centre of the bowl, which is the head.
        outer: Horizontal and vertical radius of the bowl.
        inner: Horizontal and vertical radius of the hole in the bowl.
        stem_width: Width of the stem.
        stem_top: Where the stem starts.
        arm_start: Width of the curled arm where it leaves the stem.
        arm_end: Width of the arm at its tip.
        eye: Radius of the eye.
    """

    head: tuple[float, float]
    outer: tuple[float, float]
    inner: tuple[float, float]
    stem_width: float
    stem_top: float
    arm_start: float
    arm_end: float
    eye: float


DETAILS = {
    "full": Proportions((70, 50), (27, 29), (13, 15), 16, 26, 16, 6, 6.5),
    "small": Proportions((68, 49), (30, 32), (11, 12.5), 19, 26, 19, 8, 7.5),
}


@dataclass(frozen=True)
class MarkScheme:
    """The colours of one variant of the mark.

    Attributes:
        badge: Fill of the rounded badge, or ``"none"`` for the letter alone.
        letter: Colour of the p.
        eye: Colour of the eye, the one highlight.
    """

    badge: str
    letter: str
    eye: str


def ellipse_points(centre: tuple[float, float], radii: tuple[float, float], reverse: bool = False) -> np.ndarray:
    """Points of an ellipse, for a path with a hole.

    Args:
        centre: Centre of the ellipse.
        radii: Horizontal and vertical radius.
        reverse: Whether to run clockwise, which cuts a hole from a counter-clockwise outline.

    Returns:
        An array of shape ``(90, 2)``.
    """
    angle = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    points = np.column_stack([centre[0] + radii[0] * np.cos(angle), centre[1] + radii[1] * np.sin(angle)])
    return points[::-1] if reverse else points


def draw_mark(axes: Axes, scheme: MarkScheme, detail: str = "full") -> None:
    """Draw the mark in the 120 by 120 box of ``axes``.

    Args:
        axes: Axes with limits 0..120 on both axes and y inverted.
        scheme: The colours.
        detail: ``"full"`` or ``"small"``.

    Raises:
        ValueError: If ``detail`` is not ``"full"`` or ``"small"``.
    """
    if detail not in DETAILS:
        raise ValueError(f"detail must be 'full' or 'small', got {detail!r}")
    shape = DETAILS[detail]
    centre = shape.head
    if scheme.badge != "none":
        box = FancyBboxPatch(
            (BADGE_MARGIN, BADGE_MARGIN),
            BADGE_SIZE,
            BADGE_SIZE,
            boxstyle=f"round,pad=0,rounding_size={BADGE_RADIUS}",
            fc=scheme.badge,
            ec="none",
        )
        axes.add_patch(box)
    ring = np.vstack([ellipse_points(centre, shape.outer), ellipse_points(centre, shape.inner, reverse=True)])
    codes = [OutlinePath.MOVETO] + [OutlinePath.LINETO] * 89 + [OutlinePath.MOVETO] + [OutlinePath.LINETO] * 89
    axes.add_patch(PathPatch(OutlinePath(ring, codes), fc=scheme.letter, ec="none"))
    stem_width, stem_top = shape.stem_width, shape.stem_top
    left = centre[0] - shape.outer[0] - stem_width + 6
    axes.add_patch(
        FancyBboxPatch(
            (left, stem_top),
            stem_width,
            86 - stem_top,
            boxstyle=f"round,pad=0,rounding_size={stem_width / 2}",
            fc=scheme.letter,
            ec="none",
        )
    )
    middle = left + stem_width / 2
    curl = bezier([(middle, 72), (middle, 106), (80, 116), (88, 88)])
    arm_start, arm_end = shape.arm_start, shape.arm_end
    axes.add_patch(Polygon(tapered(curl, arm_start, arm_end), fc=scheme.letter, ec="none"))
    axes.add_patch(Circle((88, 88), arm_end / 2, fc=scheme.letter, ec="none"))
    axes.add_patch(Circle(centre, shape.eye, fc=scheme.eye, ec="none"))
