"""Layout of the two ways to forecast several steps ahead: one model for each horizon, or one model used repeatedly.

A pure function that returns a ``Layout`` of inch positions; nothing here draws.
"""

from pweza.diagrams.arrange import BLOCK_POINTS, MARGIN, TITLE_SPACE
from pweza.diagrams.components import Block, Layout, Link
from pweza.diagrams.layout import check_words_fit

KINDS = ("direct", "recursive")
MAXIMUM_HORIZONS = 5
ROW_HEIGHT = 0.5
DIRECT_GAP = 0.2
RECURSIVE_GAP = 0.5  # room between rows for the arrow that feeds a forecast back
COLUMN_GAP = 0.45


def input_text(step: int) -> str:
    """What the model is given at a step of the recursive strategy.

    Args:
        step: The step, one for the first.

    Returns:
        The text of the input block.

    Examples:
        >>> input_text(3)
        'History and t+1, t+2'
    """
    if step == 1:
        return "History"
    fed = ", ".join(f"t+{later}" for later in range(1, step))
    return f"History and {fed}"


def strategies_layout(
    kind: str, *, horizons: int = 3, width: float, title: str | None = None, subtitle: str = ""
) -> Layout:
    """Lay out how a forecast several steps ahead is produced, for the direct or the recursive strategy.

    The direct strategy fits one model for each horizon, and every model reads the same history. The recursive
    strategy fits one model and feeds each forecast back as an input for the next step.

    Args:
        kind: ``"direct"`` or ``"recursive"``.
        horizons: Number of steps ahead drawn, two to five.
        width: Width of the diagram, inches.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout.

    Raises:
        ValueError: If the kind is unknown, the number of horizons is outside two to five, or a label does not fit.

    Examples:
        >>> layout = strategies_layout("direct", horizons=3, width=5.0)
        >>> len(layout.blocks), len(layout.links)
        (7, 6)
    """
    if kind not in KINDS:
        raise ValueError(f"unknown strategy {kind!r}; choose one of {', '.join(KINDS)}")
    if not 2 <= horizons <= MAXIMUM_HORIZONS:
        raise ValueError(f"a strategy shows between 2 and {MAXIMUM_HORIZONS} horizons, got {horizons}")
    column = (width - 2 * MARGIN - 2 * COLUMN_GAP) / 3
    lefts = [MARGIN + index * (column + COLUMN_GAP) for index in range(3)]
    gap = DIRECT_GAP if kind == "direct" else RECURSIVE_GAP
    header = TITLE_SPACE if title else 0.0
    rows = horizons * ROW_HEIGHT + (horizons - 1) * gap
    height = 2 * MARGIN + rows + header
    top = height - MARGIN - header
    bottoms = [top - ROW_HEIGHT - index * (ROW_HEIGHT + gap) for index in range(horizons)]
    forecasts = [f"Forecast t+{step}" for step in range(1, horizons + 1)]
    models = [f"Model {step}" for step in range(1, horizons + 1)] if kind == "direct" else ["Model"] * horizons
    check_words_fit([*forecasts, *models, input_text(horizons)], column, BLOCK_POINTS, "box")
    blocks: list[Block] = []
    links: list[Link] = []
    if kind == "direct":
        blocks.append(Block((lefts[0], bottoms[-1], column, rows), "History", "subject"))
    for index, bottom in enumerate(bottoms):
        middle = bottom + ROW_HEIGHT / 2
        if kind == "recursive":
            blocks.append(Block((lefts[0], bottom, column, ROW_HEIGHT), input_text(index + 1), "subject"))
        blocks.append(Block((lefts[1], bottom, column, ROW_HEIGHT), models[index], "support"))
        blocks.append(Block((lefts[2], bottom, column, ROW_HEIGHT), forecasts[index], "highlight"))
        links.append(Link(((lefts[0] + column, middle), (lefts[1], middle))))
        links.append(Link(((lefts[1] + column, middle), (lefts[2], middle))))
        if kind == "recursive" and index < horizons - 1:
            cross = bottom - gap / 2
            feed = lefts[2] + column / 2
            links.append(
                Link(
                    (
                        (feed, bottom),
                        (feed, cross),
                        (lefts[0] + column / 2, cross),
                        (lefts[0] + column / 2, bottom - gap),
                    ),
                    "fed back" if index == 0 else None,
                    "highlight",
                )
            )
    return Layout(tuple(blocks), tuple(links), width, round(height, 6), title, subtitle)
