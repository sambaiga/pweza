"""Layout of the information available at a forecast origin: what is known, what is planned and what is unknown.

A pure function that returns a ``Layout`` of inch positions; nothing here draws.
"""

from pweza.diagrams.arrange import BLOCK_POINTS, MARGIN, TITLE_SPACE
from pweza.diagrams.components import Block, Label, Layout, Rule
from pweza.diagrams.layout import check_words_fit, wrap_text
from pweza.diagrams.procedures import CAPTION_LINE, CAPTION_POINTS

SEGMENT_ROLES = ("subject", "support", "highlight")
DEFAULT_SHARES = (0.42, 0.24, 0.34)
SEGMENT_HEIGHT = 0.62
NOTE_GAP = 0.14
ORIGIN_ROOM = 0.34  # height above the segments for the name of the origin
ORIGIN_WIDTH = 1.2  # points
NOTE_LINES = 3


def information_layout(
    history: tuple[str, str],
    known: tuple[str, str],
    unknown: tuple[str, str],
    *,
    width: float,
    origin: str = "Forecast origin",
    shares: tuple[float, float, float] = DEFAULT_SHARES,
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Lay time out from left to right in three segments, cut by a dashed line at the forecast origin.

    The history lies before the origin and the known future (a calendar, a schedule, a weather forecast) lies after
    it but is available at the origin; the unknown is what is forecast.

    Args:
        history: ``(name, note)`` of the segment before the origin.
        known: ``(name, note)`` of the segment after the origin that is known in advance.
        unknown: ``(name, note)`` of the segment that is forecast.
        width: Width of the diagram, inches.
        origin: Name written above the dashed line.
        shares: Share of the width of each segment; they must sum to one.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout.

    Raises:
        ValueError: If the shares do not sum to one or a name or note does not fit its segment.

    Examples:
        >>> layout = information_layout(("Past", "Load"), ("Planned", "Calendar"), ("Unknown", "Load"), width=6.0)
        >>> len(layout.blocks), len(layout.rules)
        (3, 1)
    """
    if abs(sum(shares) - 1.0) > 1e-9:
        raise ValueError(f"the shares must sum to one, got {sum(shares):.3f}")
    segments = (history, known, unknown)
    span = width - 2 * MARGIN
    widths = [share * span for share in shares]
    check_words_fit([name for name, _ in segments], min(widths), BLOCK_POINTS, "segment")
    check_words_fit([note for _, note in segments], min(widths), CAPTION_POINTS, "note")
    notes = [
        wrap_text(note, segment_width, CAPTION_POINTS)
        for (_, note), segment_width in zip(segments, widths, strict=True)
    ]
    note_height = max(text.count("\n") + 1 for text in notes) * CAPTION_LINE
    header = TITLE_SPACE if title else 0.0
    height = 2 * MARGIN + ORIGIN_ROOM + SEGMENT_HEIGHT + NOTE_GAP + note_height + header
    bottom = MARGIN + note_height + NOTE_GAP
    blocks: list[Block] = []
    labels: list[Label] = []
    left = MARGIN
    for (name, _), note, role, segment_width in zip(segments, notes, SEGMENT_ROLES, widths, strict=True):
        blocks.append(Block((left, bottom, segment_width, SEGMENT_HEIGHT), name, role))
        labels.append(Label((left + segment_width / 2, bottom - NOTE_GAP), note, "muted", -3.0, False, "center", "top"))
        left += segment_width
    cut = MARGIN + widths[0]
    top = bottom + SEGMENT_HEIGHT
    rules = (Rule((cut, bottom - NOTE_GAP / 2), (cut, top + ORIGIN_ROOM * 0.55), True, "muted", ORIGIN_WIDTH),)
    labels.append(Label((cut, top + ORIGIN_ROOM * 0.8), origin, "ink", -2.0, True, "center", "center"))
    return Layout(tuple(blocks), (), width, round(height, 6), title, subtitle, labels=tuple(labels), rules=rules)
