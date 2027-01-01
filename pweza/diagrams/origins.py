"""Layout of the information available at a forecast origin: one lane for each kind of input, cut at the origin.

A pure function that returns a ``Layout`` of inch positions with one region for the sketch of the lanes; nothing here
draws. The sketch is ``pweza.diagrams.inputs.information_sketch``.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from pweza.diagrams.arrange import MARGIN, TITLE_SPACE
from pweza.diagrams.components import Layout, Region

STATES = ("seen", "forecast", "unseen", "none")
BEFORE_STATES = ("seen", "none")
MINIMUM_ROWS = 2
MAXIMUM_ROWS = 5
HEADER_HEIGHT = 0.95  # room for the legend, the brackets and the origin
FOOTER_HEIGHT = 0.3  # room for the time arrow
ROW_HEIGHT = 0.85


@dataclass(frozen=True, slots=True)
class Input:
    """One kind of input of a forecasting model and what of it is available at the origin.

    Attributes:
        name: Name of the kind of input, written in bold; it may hold mathematics between dollar signs.
        note: What the input is, for example ``"load or sales"``.
        icon: Name of a Bootstrap icon.
        before: ``"seen"`` when the input is observed before the origin, otherwise ``"none"``.
        after: After the origin: ``"seen"`` when it is known in advance, ``"forecast"`` when it is issued as a forecast
            at the origin, ``"unseen"`` when it is not available, or ``"none"`` when it has no values there.
        after_note: A short text written in the panel after the origin, for example ``"Unknown at the origin"``.
    """

    name: str
    note: str
    icon: str
    before: str = "seen"
    after: str = "unseen"
    after_note: str = ""


def information_layout(
    inputs: Sequence[Input],
    *,
    width: float,
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Lay out the space for lanes of inputs, cut by the forecast origin.

    Args:
        inputs: The kinds of input from the top, two to five.
        width: Width of the diagram, inches.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout, with one region for the sketch.

    Raises:
        ValueError: If the number of lanes is outside two to five or a state is not known.

    Examples:
        >>> lane = Input("History", "load", "graph-up")
        >>> layout = information_layout([lane, lane], width=6.0)
        >>> len(layout.regions), layout.height > 2.0
        (1, True)
    """
    count = len(inputs)
    if not MINIMUM_ROWS <= count <= MAXIMUM_ROWS:
        raise ValueError(f"information shows between {MINIMUM_ROWS} and {MAXIMUM_ROWS} lanes, got {count}")
    for lane in inputs:
        if lane.before not in BEFORE_STATES:
            raise ValueError(
                f"unknown state {lane.before!r} before the origin; choose one of {', '.join(BEFORE_STATES)}"
            )
        if lane.after not in STATES:
            raise ValueError(f"unknown state {lane.after!r} after the origin; choose one of {', '.join(STATES)}")
    header = TITLE_SPACE if title else 0.0
    body = HEADER_HEIGHT + count * ROW_HEIGHT + FOOTER_HEIGHT
    region = Region((MARGIN, MARGIN, width - 2 * MARGIN, body), "information")
    return Layout((), (), width, round(body + 2 * MARGIN + header, 6), title, subtitle, regions=(region,))
