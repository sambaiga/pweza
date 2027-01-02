"""Layout of a network: a trunk line fed by a source at one end, with things tapped off it and a quantity over each.

A pure function that returns a ``Layout`` of inch positions; nothing here draws.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from pweza.choices import PICTOGRAM_NAMES
from pweza.diagrams.arrange import MARGIN, TITLE_SPACE
from pweza.diagrams.chains import DOT, GROUND_ROW, GROUND_WIDTH, NAME_ROW, PICTURE_HEIGHT
from pweza.diagrams.components import Glyph, Label, Layout, Link, Pictogram, Rule, Shape
from pweza.diagrams.layout import check_words_fit, wrap_text
from pweza.diagrams.procedures import CAPTION_LINE, CAPTION_POINTS, TITLE_POINTS

MINIMUM_TAPS = 1
MAXIMUM_TAPS = 6
TRUNK_RISE = 0.95  # height of the trunk above the ground line, inches
TRUNK_WIDTH = 1.6  # points
SOURCE_INSET = 0.38  # distance of the source from the left edge, inches
TAP_INSET = 0.45  # distance of the last tap from the right edge, inches
LABEL_RISE = 0.62  # height of the labels above the trunk, inches
LABEL_GAP = 0.13  # distance of the text from the dotted line that reaches it, inches
COIL_SHARE = 0.88  # height of the coil of the transformer pictogram as a share of its height
COMPANION_HEIGHT = 0.2
GLYPH_POINTS = 10.0
DROP_GAP = 0.05


@dataclass(frozen=True, slots=True)
class Tap:
    """A thing tapped off the trunk, or the source that feeds it.

    Attributes:
        name: Name written under the ground line; empty for none.
        picture: Name of a pictogram (``pweza.choices.PICTOGRAM_NAMES``) standing on the ground line.
        quantity: The quantity drawn over it, written in bold; empty for none.
        unit: The unit of the quantity, under it.
        icon: Name of a Bootstrap icon written before the quantity; empty for none.
        tone: Colour of the quantity and its icon: ``"subject"`` or ``"highlight"``.
        align: Which side of its dotted line the quantity is written: ``"left"`` of the text to the right of the
            line, or ``"right"`` for text that ends at the line.
        companion: Name of a second pictogram drawn small beside the first, such as ``"car"``; empty for none.
        lift: Extra height of the quantity above the trunk, inches, so that neighbouring quantities can be staggered.
    """

    name: str = ""
    picture: str = "house"
    quantity: str = ""
    unit: str = ""
    icon: str = ""
    tone: str = "subject"
    align: str = "left"
    companion: str = ""
    lift: float = 0.0


def check_tap(tap: Tap) -> None:
    """Refuse a tap whose pictograms, tone or alignment are not known.

    Args:
        tap: The tap.

    Raises:
        ValueError: If a pictogram is not one of ``PICTOGRAM_NAMES``, the tone is not ``subject`` or ``highlight``, or
            the alignment is not ``left`` or ``right``.
    """
    for picture in (tap.picture, tap.companion):
        if picture and picture not in PICTOGRAM_NAMES:
            raise ValueError(f"unknown pictogram {picture!r}; choose one of {', '.join(PICTOGRAM_NAMES)}")
    if tap.tone not in ("subject", "highlight"):
        raise ValueError(f"a tap's tone is subject or highlight, got {tap.tone!r}")
    if tap.align not in ("left", "right"):
        raise ValueError(f"a tap's alignment is left or right, got {tap.align!r}")


def quantity_marks(tap: Tap, x: float, trunk_y: float, slot: float) -> tuple[list[Label], list[Glyph], list[Rule]]:
    """The dotted line, the glyph and the text of the quantity over a tap.

    Args:
        tap: The tap.
        x: Horizontal position of its dotted line, inches.
        trunk_y: Height of the trunk, inches.
        slot: Width available to the text, inches.

    Returns:
        The labels, the glyphs and the rules.
    """
    base = trunk_y + LABEL_RISE + tap.lift
    side = 1.0 if tap.align == "left" else -1.0
    text = wrap_text(tap.quantity, slot, TITLE_POINTS)
    lift = CAPTION_LINE * 1.2 if tap.unit else 0.0
    labels = [Label((x + side * LABEL_GAP, base + lift), text, tap.tone, -2.0, True, tap.align, "bottom")]
    if tap.unit:
        labels.append(Label((x + side * LABEL_GAP, base), tap.unit, "muted", -3.0, False, tap.align, "bottom"))
    glyphs = [Glyph((x, base + lift + 0.08), tap.icon, tap.tone, GLYPH_POINTS)] if tap.icon else []
    rules = [Rule((x, trunk_y + DOT), (x, base - 0.02), True, tap.tone, 0.8)]
    return labels, glyphs, rules


def network_layout(
    source: Tap,
    taps: Sequence[Tap],
    *,
    width: float,
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Lay out a trunk line with a source at its left end and taps along it, each with a quantity over it.

    The source stands on a pole as tall as the trunk is high, so its ``picture`` should be ``"transformer"``; each
    tap stands on the ground line and is joined to the trunk by a dotted drop. The quantity of the source is written
    over it with an arrow down to it.

    Args:
        source: What feeds the trunk, at the left.
        taps: What is tapped off the trunk, from left to right, one to six.
        width: Width of the diagram, inches.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout.

    Raises:
        ValueError: If the number of taps is not between one and six, a pictogram, tone or alignment is not known, or
            a name or quantity does not fit.

    Examples:
        >>> layout = network_layout(Tap(picture="transformer"), [Tap("Houses", "house", "Demand", "kW")], width=5.0)
        >>> len(layout.pictograms), len(layout.rules)
        (2, 4)
    """
    count = len(taps)
    if not MINIMUM_TAPS <= count <= MAXIMUM_TAPS:
        raise ValueError(f"a network shows between {MINIMUM_TAPS} and {MAXIMUM_TAPS} taps, got {count}")
    for tap in (source, *taps):
        check_tap(tap)
    first, last = SOURCE_INSET + MARGIN, width - TAP_INSET
    slot = (last - first) / count
    check_words_fit([tap.name for tap in (source, *taps)], slot, CAPTION_POINTS, "name")
    check_words_fit([tap.quantity for tap in (source, *taps)], slot * 0.9, TITLE_POINTS, "quantity")
    ground_y = NAME_ROW + GROUND_ROW
    trunk_y = ground_y + TRUNK_RISE
    xs = [first + slot * (index + 1 - 0.5) + 0.2 for index in range(count)]
    source_x = first
    labels: list[Label] = []
    glyphs: list[Glyph] = []
    rules: list[Rule] = [
        Rule((MARGIN, ground_y), (width - MARGIN, ground_y), False, "grey", GROUND_WIDTH),
        Rule((source_x + DOT, trunk_y), (width - MARGIN, trunk_y), False, "muted", TRUNK_WIDTH),
    ]
    pictograms = [Pictogram((source_x, ground_y + 0.02), source.picture, (trunk_y - ground_y) / COIL_SHARE)]
    shapes: list[Shape] = []
    links: list[Link] = []
    if source.name:
        labels.append(Label((source_x, NAME_ROW), source.name, "ink", -3.0, True, "left", "center"))
    if source.quantity:
        quantity_labels, quantity_glyphs, _ = quantity_marks(source, source_x, trunk_y, slot * 1.4)
        labels.extend(quantity_labels)
        glyphs.extend(quantity_glyphs)
        links.append(Link(((source_x, trunk_y + LABEL_RISE + source.lift - 0.04), (source_x, trunk_y + 0.3)), None))
    for tap, x in zip(taps, xs, strict=True):
        pictograms.append(Pictogram((x, ground_y + 0.02), tap.picture, PICTURE_HEIGHT))
        if tap.companion:
            pictograms.append(Pictogram((x + 0.3, ground_y + 0.02), tap.companion, COMPANION_HEIGHT))
        if tap.name:
            labels.append(Label((x, NAME_ROW), tap.name, "ink", -3.0, True, "center", "center"))
        rules.append(Rule((x, ground_y + PICTURE_HEIGHT + DROP_GAP), (x, trunk_y - DOT / 2), True, None, 0.6))
        shapes.append(Shape("ellipse", (x - DOT / 2, trunk_y - DOT / 2, DOT, DOT), "subject", 0.0, False))
        if tap.quantity:
            quantity_labels, quantity_glyphs, quantity_rules = quantity_marks(tap, x, trunk_y, slot * 0.9)
            labels.extend(quantity_labels)
            glyphs.extend(quantity_glyphs)
            rules.extend(quantity_rules)
    header = TITLE_SPACE if title else 0.0
    tallest = max(tap.lift for tap in (source, *taps) if tap.quantity)
    height = trunk_y + LABEL_RISE + tallest + 3 * CAPTION_LINE + MARGIN + header
    return Layout(
        (),
        tuple(links),
        width,
        round(height, 6),
        title,
        subtitle,
        labels=tuple(labels),
        rules=tuple(rules),
        shapes=tuple(shapes),
        glyphs=tuple(glyphs),
        pictograms=tuple(pictograms),
    )
