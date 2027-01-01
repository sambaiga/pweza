"""Layout of what is known before and after a cut in time: one lane for each track, cut at one moment.

A pure function that returns a ``Layout`` of inch positions with one region for the sketch of the lanes; nothing here
draws. The sketch is ``pweza.diagrams.tracks.cutoff_sketch``.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from pweza.diagrams.arrange import MARGIN, TITLE_SPACE
from pweza.diagrams.components import Layout, Region

STATES = ("known", "predicted", "unknown", "none")
BEFORE_STATES = ("known", "none")
MINIMUM_ROWS = 2
MAXIMUM_ROWS = 5
HEADER_HEIGHT = 0.95  # room for the legend, the brackets and the origin
FOOTER_HEIGHT = 0.3  # room for the time arrow
ROW_HEIGHT = 0.85


@dataclass(frozen=True, slots=True)
class Track:
    """One track of a cutoff diagram: what of it is known before and after the cut.

    Attributes:
        name: Name of the track, written in bold; it may hold mathematics between dollar signs.
        note: What the track is, for example ``"load or sales"``.
        icon: Name of a Bootstrap icon.
        before: ``"known"`` when the track is observed before the cut, otherwise ``"none"``.
        after: After the cut: ``"known"`` when it is known in advance, ``"predicted"`` when it is issued as a prediction
            at the cut, ``"unknown"`` when it is not available, or ``"none"`` when it has no values there.
        after_note: A short text written in the panel after the cut, for example ``"Unknown at the cut"``.
    """

    name: str
    note: str
    icon: str
    before: str = "known"
    after: str = "unknown"
    after_note: str = ""


def cutoff_layout(
    tracks: Sequence[Track],
    *,
    width: float,
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Lay out the space for lanes of tracks, cut at one moment.

    Args:
        tracks: The tracks from the top, two to five.
        width: Width of the diagram, inches.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout, with one region for the sketch.

    Raises:
        ValueError: If the number of lanes is outside two to five or a state is not known.

    Examples:
        >>> lane = Track("History", "load", "graph-up")
        >>> layout = cutoff_layout([lane, lane], width=6.0)
        >>> len(layout.regions), layout.height > 2.0
        (1, True)
    """
    count = len(tracks)
    if not MINIMUM_ROWS <= count <= MAXIMUM_ROWS:
        raise ValueError(f"a cutoff shows between {MINIMUM_ROWS} and {MAXIMUM_ROWS} lanes, got {count}")
    for lane in tracks:
        if lane.before not in BEFORE_STATES:
            raise ValueError(f"unknown state {lane.before!r} before the cut; choose one of {', '.join(BEFORE_STATES)}")
        if lane.after not in STATES:
            raise ValueError(f"unknown state {lane.after!r} after the cut; choose one of {', '.join(STATES)}")
    header = TITLE_SPACE if title else 0.0
    body = HEADER_HEIGHT + count * ROW_HEIGHT + FOOTER_HEIGHT
    region = Region((MARGIN, MARGIN, width - 2 * MARGIN, body), "cutoff")
    return Layout((), (), width, round(body + 2 * MARGIN + header, 6), title, subtitle, regions=(region,))
