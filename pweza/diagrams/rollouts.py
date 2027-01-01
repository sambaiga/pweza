"""Layout of the two ways to forecast several steps ahead: one model for each horizon, or one model used repeatedly.

A pure function that returns a ``Layout`` of inch positions with one region for the sketch of the series; nothing here
draws. The sketch is ``pweza.diagrams.trajectories.rollout_sketch``.
"""

from pweza.diagrams.arrange import MARGIN, TITLE_SPACE
from pweza.diagrams.components import Layout, Region

KINDS = ("direct", "recursive")
MINIMUM_HORIZONS = 2
MAXIMUM_HORIZONS = 5
BODY_SHARE = 0.7  # height of the sketch as a share of its width


def rollout_layout(kind: str, *, steps: int = 3, width: float, title: str | None = None, subtitle: str = "") -> Layout:
    """Lay out the space for a series with its predictions, for the direct or the recursive rollout.

    The direct rollout fits one model for each step, and every model starts at the cut. The recursive
    rollout fits one model and starts each step from the prediction of the step before.

    Args:
        kind: ``"direct"`` or ``"recursive"``.
        steps: Number of steps drawn, two to five.
        width: Width of the diagram, inches.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout, with one region for the sketch.

    Raises:
        ValueError: If the kind is unknown or the number of steps is outside two to five.

    Examples:
        >>> layout = rollout_layout("direct", steps=3, width=5.0)
        >>> len(layout.regions), layout.height > 3.0
        (1, True)
    """
    if kind not in KINDS:
        raise ValueError(f"unknown rollout {kind!r}; choose one of {', '.join(KINDS)}")
    if not MINIMUM_HORIZONS <= steps <= MAXIMUM_HORIZONS:
        raise ValueError(f"a rollout shows between 2 and {MAXIMUM_HORIZONS} steps, got {steps}")
    header = TITLE_SPACE if title else 0.0
    body = BODY_SHARE * width
    region = Region((MARGIN, MARGIN, width - 2 * MARGIN, body), kind)
    return Layout((), (), width, round(body + 2 * MARGIN + header, 6), title, subtitle, regions=(region,))
