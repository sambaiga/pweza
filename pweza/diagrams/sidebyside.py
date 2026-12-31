"""The contrast form: two diagrams side by side under headings, with a verdict under each."""

from collections.abc import Sequence

from pweza.diagrams.components import Label, Layout, Rule

HEADING_SPACE = 0.42
VERDICT_SPACE = 0.34
TITLE_SPACE = 0.55


def contrast_layout(
    left: Layout,
    right: Layout,
    *,
    headings: tuple[str, str],
    verdicts: tuple[str, str] | None = None,
    tones: tuple[str, str] = ("muted", "subject"),
    gap: float = 0.5,
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Place two layouts side by side as a contrast: a heading over each, a divider, and a verdict under each.

    Any two layouts can be contrasted: two flows, a flow and a procedure, or hand-built ones with regions for
    sketches. The two are bottom-aligned, and the contrast keeps their regions in order, left first.

    Args:
        left: The first layout, for example the usual approach.
        right: The second layout, for example the proposed one.
        headings: A heading for each side.
        verdicts: One line under each side saying what it shows, or ``None`` for none.
        tones: The tone of each heading and verdict: ``"ink"``, ``"muted"``, ``"subject"`` or ``"highlight"``.
        gap: Space between the two layouts, inches.
        title: Heading of the whole diagram.
        subtitle: One line under the heading.

    Returns:
        The combined layout.

    Raises:
        ValueError: If ``gap`` is negative.

    Examples:
        >>> from pweza.diagrams.arrange import flow_layout
        >>> a = flow_layout(["Context", "QVN"], width=2.5)
        >>> b = flow_layout(["Context", "FPN", "QVN"], width=3.5)
        >>> both = contrast_layout(a, b, headings=("Standard", "FPQR"), verdicts=("Fixed levels", "Learned levels"))
        >>> round(both.width, 2), len(both.blocks)
        (6.5, 5)
    """
    if gap < 0:
        raise ValueError("the gap between the two sides cannot be negative")
    foot = VERDICT_SPACE if verdicts else 0.0
    header = TITLE_SPACE if title else 0.0
    body = max(left.height, right.height)
    right_left = left.width + gap
    sides = (left.moved(0.0, foot), right.moved(right_left, foot))
    centres = (left.width / 2, right_left + right.width / 2)
    labels = [
        Label((centre, foot + body + HEADING_SPACE / 2), heading, tone, 0.0, True, "center", "center")
        for centre, heading, tone in zip(centres, headings, tones, strict=True)
    ]
    if verdicts:
        labels += [
            Label((centre, foot / 2), verdict, tone, -2.0, True, "center", "center")
            for centre, verdict, tone in zip(centres, verdicts, tones, strict=True)
        ]
    divider_x = left.width + gap / 2
    divider = Rule((divider_x, foot), (divider_x, foot + body + HEADING_SPACE * 0.8), dashed=True)
    return combine(
        sides,
        width=right_left + right.width,
        height=foot + body + HEADING_SPACE + header,
        labels=labels,
        rules=[divider],
        title=title,
        subtitle=subtitle,
    )


def combine(
    layouts: Sequence[Layout],
    *,
    width: float,
    height: float,
    labels: Sequence[Label] = (),
    rules: Sequence[Rule] = (),
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Join already placed layouts into one, adding labels and rules of its own.

    The headings of the inner layouts are dropped; the combined layout has its own.

    Args:
        layouts: Layouts already moved to their places.
        width: Width of the whole, inches.
        height: Height of the whole, inches.
        labels: Extra labels.
        rules: Extra rules.
        title: Heading of the whole.
        subtitle: One line under the heading.

    Returns:
        The combined layout, with the inner shapes in the order given.
    """
    return Layout(
        tuple(item for layout in layouts for item in layout.blocks),
        tuple(item for layout in layouts for item in layout.links),
        width,
        round(height, 6),
        title,
        subtitle,
        cards=tuple(item for layout in layouts for item in layout.cards),
        labels=(*(item for layout in layouts for item in layout.labels), *labels),
        badges=tuple(item for layout in layouts for item in layout.badges),
        rules=(*(item for layout in layouts for item in layout.rules), *rules),
        groups=tuple(item for layout in layouts for item in layout.groups),
        regions=tuple(item for layout in layouts for item in layout.regions),
        shapes=tuple(item for layout in layouts for item in layout.shapes),
    )
