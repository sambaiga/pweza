"""Layout of the two ways to forecast several steps ahead: one model for each horizon, or one model used repeatedly.

A pure function that returns a ``Layout`` of inch positions with one region for the sketch of the series; nothing here
draws. The sketch is ``pweza.diagrams.trajectories.strategy_sketch``.
"""

from pweza.diagrams.arrange import MARGIN, TITLE_SPACE
from pweza.diagrams.components import Layout, Region

KINDS = ("direct", "recursive")
MINIMUM_HORIZONS = 2
MAXIMUM_HORIZONS = 5
BODY_SHARE = 0.7  # height of the sketch as a share of its width


def strategies_layout(
    kind: str, *, horizons: int = 3, width: float, title: str | None = None, subtitle: str = ""
) -> Layout:
    """Lay out the space for a series with its forecasts, for the direct or the recursive strategy.

    The direct strategy fits one model for each horizon, and every model starts at the forecast origin. The recursive
    strategy fits one model and starts each hop from the forecast of the hop before.

    Args:
        kind: ``"direct"`` or ``"recursive"``.
        horizons: Number of steps ahead drawn, two to five.
        width: Width of the diagram, inches.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout, with one region for the sketch.

    Raises:
        ValueError: If the kind is unknown or the number of horizons is outside two to five.

    Examples:
        >>> layout = strategies_layout("direct", horizons=3, width=5.0)
        >>> len(layout.regions), layout.height > 3.0
        (1, True)
    """
    if kind not in KINDS:
        raise ValueError(f"unknown strategy {kind!r}; choose one of {', '.join(KINDS)}")
    if not MINIMUM_HORIZONS <= horizons <= MAXIMUM_HORIZONS:
        raise ValueError(f"a strategy shows between 2 and {MAXIMUM_HORIZONS} horizons, got {horizons}")
    header = TITLE_SPACE if title else 0.0
    body = BODY_SHARE * width
    region = Region((MARGIN, MARGIN, width - 2 * MARGIN, body), kind)
    return Layout((), (), width, round(body + 2 * MARGIN + header, 6), title, subtitle, regions=(region,))
