"""Layout of nested sets: circles inside circles, with an optional set that overlaps the outer ones.

A pure function that returns a ``Layout`` of inch positions; nothing here draws.
"""

from collections.abc import Sequence

from pweza.diagrams.components import Label, Layout, Shape
from pweza.diagrams.layout import check_words_fit, wrap_text
from pweza.diagrams.procedures import CAPTION_POINTS, TITLE_POINTS

MAXIMUM_LEVELS = 5
SHRINK = 0.72  # radius of a circle as a share of the circle around it
OUTER_TINT = 0.9
TINT_STEP = 0.12
OUTER_SHARE = 0.56  # share of the width the outermost circle takes when a set overlaps it
OVERLAP_WIDTH = 0.5  # width of the overlapping set, as a share of the width
OVERLAP_HEIGHT = 0.42
OVERLAP_TINT = 0.82
LABEL_SHARE = 0.8  # share of a circle's diameter that its label may use
HEADER_ROW = 0.55
MARGIN = 0.05


def nested_layout(
    levels: Sequence[str],
    *,
    width: float,
    overlap: tuple[str, str] | None = None,
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Lay sets out as circles inside one another, standing on a common baseline, outermost first.

    Args:
        levels: The names of the sets from the outermost to the innermost, two to five.
        width: Width of the diagram, inches.
        overlap: ``(name, note)`` of a set that overlaps the outermost one without being inside it, or ``None``.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout.

    Raises:
        ValueError: If the number of levels is not between two and five, or a name does not fit its circle.

    Examples:
        >>> layout = nested_layout(["Artificial intelligence", "Machine learning", "Deep learning"], width=3.5)
        >>> len(layout.shapes), len(layout.labels)
        (3, 3)
    """
    count = len(levels)
    if not 2 <= count <= MAXIMUM_LEVELS:
        raise ValueError(f"nested sets show between 2 and {MAXIMUM_LEVELS} levels, got {count}")
    share = OUTER_SHARE if overlap else 1.0
    diameter = share * width - 2 * MARGIN
    diameters = [diameter * SHRINK**index for index in range(count)]
    for name, circle in zip(levels, diameters, strict=True):
        check_words_fit([name], circle * LABEL_SHARE, TITLE_POINTS, "circle")
    header = HEADER_ROW if title else 0.0
    height = diameter + 2 * MARGIN + header
    base = MARGIN
    centre_x = MARGIN + diameter / 2
    shapes: list[Shape] = []
    labels: list[Label] = []
    for index, (name, circle) in enumerate(zip(levels, diameters, strict=True)):
        shapes.append(
            Shape(
                "ellipse",
                (centre_x - circle / 2, base, circle, circle),
                "subject",
                max(OUTER_TINT - TINT_STEP * index, 0.5),
            )
        )
        top = base + circle if index < count - 1 else base + circle / 2 + 0.1
        nextcircle = diameters[index + 1] if index < count - 1 else 0.0
        labels.append(
            Label(
                (centre_x, base + circle - (circle - nextcircle) / 2 if index < count - 1 else top - 0.1),
                wrap_text(name, circle * LABEL_SHARE, TITLE_POINTS),
                "subject",
                -2.0,
                True,
                "center",
                "center",
            )
        )
    if overlap:
        name, note = overlap
        ellipse_width = OVERLAP_WIDTH * width
        right = width - MARGIN
        ellipse_height = max(OVERLAP_HEIGHT * height, 0.9)
        left = right - ellipse_width
        bottom = base + diameter / 2 - ellipse_height / 2 - 0.1
        check_words_fit([name, note], ellipse_width * LABEL_SHARE * 0.7, CAPTION_POINTS, "overlapping set")
        shapes.append(Shape("ellipse", (left, bottom, ellipse_width, ellipse_height), "highlight", OVERLAP_TINT))
        middle = (left + right) / 2 + ellipse_width * 0.12
        labels.append(
            Label((middle, bottom + ellipse_height / 2 + 0.08), name, "highlight", -2.0, True, "center", "center")
        )
        labels.append(
            Label(
                (middle, bottom + ellipse_height / 2 - 0.1),
                wrap_text(note, ellipse_width * 0.5, CAPTION_POINTS),
                "muted",
                -3.0,
                False,
                "center",
                "center",
            )
        )
    return Layout((), (), width, round(height, 6), title, subtitle, labels=tuple(labels), shapes=tuple(shapes))
