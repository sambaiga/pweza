"""Layouts of a procedure: ``procedure`` lays steps out as cards in a row, ``flowchart`` as a spine with a card each.

Both are pure functions that return a ``Layout`` of inch positions; nothing here draws.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from pweza.diagrams.arrange import MAXIMUM_STEPS
from pweza.diagrams.components import Badge, Block, Card, Group, Label, Layout, Link, Region, Rule
from pweza.diagrams.layout import check_words_fit, share_row, wrap_text

NOMINAL_BASE_SIZE = 10.0  # the style's base size, in points, that text is wrapped for
TITLE_POINTS = NOMINAL_BASE_SIZE - 2
CAPTION_POINTS = NOMINAL_BASE_SIZE - 3
CARD_GAP = 0.2
CARD_PADDING = 0.12
HEAD_HEIGHT = 0.5  # the row of icon badge and step number at the top of a card
SKETCH_HEIGHT = 1.0
TITLE_LINE = 0.15
CAPTION_LINE = 0.14
GROUP_BAND = 0.32

KIND_ROLES = {"work": "muted", "check": "highlight", "result": "subject"}
FLOW_PITCH = 0.49  # distance between the centres of two stages
FLOW_BREAK = 0.22  # extra distance before a stage that starts a group
FLOW_BLOCK_HEIGHT = 0.36
FLOW_LEAD = 0.26
FLOW_LEAD_NAMED = 0.36
FLOW_TAIL = 0.2
REFERENCE_WIDTH = 158.0  # millimetres: the proportions of a flowchart were drawn for a printed text block
SPINE_CENTRE = 49.0 / REFERENCE_WIDTH
SPINE_WIDTH = 50.0 / REFERENCE_WIDTH
CARD_LEFT = 82.0 / REFERENCE_WIDTH
CARD_WIDTH = 74.0 / REFERENCE_WIDTH
EXIT_LEFT = 1.5 / REFERENCE_WIDTH
EXIT_ARROW = 0.36  # room between a terminal box and the spine for the arrow and its label, inches
GROUP_ROOM_NAMED = 0.42  # distance from a named group's top edge to the centre of its first stage
GROUP_ROOM = 0.25


@dataclass(frozen=True, slots=True)
class Step:
    """One step of a procedure.

    Attributes:
        icon: Name of a Bootstrap icon.
        title: Short title of the step.
        caption: One or two sentences on what the step does.
        sketch: Whether the card holds a small drawing, which the caller draws into a region.
    """

    icon: str
    title: str
    caption: str
    sketch: bool = False


@dataclass(frozen=True, slots=True)
class Stage:
    """One stage of a flowchart.

    Attributes:
        label: Text of the stage's block.
        icon: Name of a Bootstrap icon.
        kind: ``"work"`` (muted), ``"check"`` (highlight, a check that comes from the decision, not the data) or
            ``"result"`` (subject).
        title: Title on the stage's card.
        note: One line under the title.
    """

    label: str
    icon: str
    kind: str
    title: str
    note: str


def procedure_layout(
    steps: Sequence[Step],
    *,
    width: float,
    groups: Sequence[tuple[str, int, int]] = (),
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Lay steps out as cards in a row, each with an icon, a number, an optional sketch, a title and a caption.

    Cards share one height, set by the card with the most text. Arrows join neighbouring cards. A group draws a
    labelled rule above a run of steps.

    Args:
        steps: The steps, at most six.
        width: Width of the diagram, inches.
        groups: ``(label, first step, last step)`` of each run of steps to name; indices count from 0.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout; its regions, one for each step with a sketch, are in step order.

    Raises:
        ValueError: If there are no steps or too many, a group names a step that does not exist, or the cards do
            not fit in the width.

    Examples:
        >>> layout = procedure_layout([Step("gear", "Fit", "Fit the model.", sketch=True)], width=3.0)
        >>> len(layout.regions), len(layout.cards)
        (1, 2)
    """
    count = len(steps)
    if not 1 <= count <= MAXIMUM_STEPS:
        raise ValueError(f"a procedure shows between 1 and {MAXIMUM_STEPS} steps, got {count}; group the rest")
    for label, first, last in groups:
        if not 0 <= first <= last < count:
            raise ValueError(f"group {label!r} runs from step {first} to {last}, but there are {count} steps")
    card_width, lefts = share_row(width, count, CARD_GAP, 0.0)
    text_width = card_width - 2 * CARD_PADDING
    check_words_fit([step.title for step in steps], card_width, TITLE_POINTS, "card")
    titles = [wrap_text(step.title, text_width, TITLE_POINTS) for step in steps]
    captions = [wrap_text(step.caption, text_width, CAPTION_POINTS) for step in steps]
    sketch_height = SKETCH_HEIGHT if any(step.sketch for step in steps) else 0.0
    title_height = max(text.count("\n") + 1 for text in titles) * TITLE_LINE
    caption_height = max(text.count("\n") + 1 for text in captions) * CAPTION_LINE
    body = HEAD_HEIGHT + sketch_height + title_height + caption_height + 3 * CARD_PADDING
    band = GROUP_BAND if groups else 0.0
    header = 0.55 if title else 0.0
    height = body + band + header
    top = body
    cards: list[Card] = []
    labels: list[Label] = []
    badges: list[Badge] = []
    regions: list[Region] = []
    links: list[Link] = []
    for index, (left, step) in enumerate(zip(lefts, steps, strict=True)):
        cards.append(Card((left, 0.0, card_width, body), "muted"))
        centre_y = top - HEAD_HEIGHT / 2
        badges.append(Badge((left + 0.3, centre_y), step.icon, "subject", filled=False))
        labels.append(
            Label((left + card_width - 0.14, centre_y), str(index + 1), "muted", 1.0, True, "right", "center")
        )
        cursor = top - HEAD_HEIGHT
        if step.sketch:
            cards.append(Card((left + 0.08, cursor - sketch_height, card_width - 0.16, sketch_height), None))
            regions.append(
                Region((left + 0.14, cursor - sketch_height + 0.06, card_width - 0.28, sketch_height - 0.12), "sketch")
            )
        cursor -= sketch_height + CARD_PADDING
        labels.append(Label((left + CARD_PADDING, cursor), titles[index], "ink", -2.0, True, "left", "top"))
        cursor -= title_height + CARD_PADDING / 2
        labels.append(Label((left + CARD_PADDING, cursor), captions[index], "muted", -3.0, False, "left", "top"))
        if index < count - 1:
            links.append(Link(((left + card_width + 0.02, centre_y), (left + card_width + CARD_GAP - 0.02, centre_y))))
    rules: list[Rule] = []
    for label, first, last in groups:
        rule_y = body + band * 0.55
        rules.append(Rule((lefts[first], rule_y), (lefts[last] + card_width, rule_y), False, "subject"))
        labels.append(Label((lefts[first], rule_y + 0.1), label, "subject", -1.0, True, "left", "center"))
    return Layout(
        (),
        tuple(links),
        width,
        round(height, 6),
        title,
        subtitle,
        cards=tuple(cards),
        labels=tuple(labels),
        badges=tuple(badges),
        rules=tuple(rules),
        regions=tuple(regions),
    )


def flowchart_layout(
    stages: Sequence[Stage],
    *,
    width: float,
    exits: dict[int, tuple[str, str]] | None = None,
    groups: Sequence[tuple[int, int, str]] = (),
    breaks: Sequence[int] = (),
    branches: bool = False,
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Lay a procedure out as a spine of stages going down, each with a card on the right.

    A stage drawn as a question leaves the spine to the left on its No branch, to a small terminal box. A dashed
    group can enclose a run of stages. Working stages are muted, a check that comes from the decision is highlight,
    and the result is the subject colour.

    Args:
        stages: The stages, in order from the top.
        width: Width of the diagram, inches.
        exits: For a stage that is a question, the two lines of the terminal box its No branch leads to, by stage
            index.
        groups: ``(first stage, last stage, name)`` of each dashed group; a named group needs a ``breaks`` entry
            before it so that the name has room.
        breaks: Indices of stages that are preceded by an extra gap.
        branches: Whether every stage but the last is a question whose Yes branch leads to its card and whose No
            branch continues down the spine.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout.

    Raises:
        ValueError: If there are no stages, a stage has an unknown kind, or a group or exit names a missing stage.

    Examples:
        >>> stages = [
        ...     Stage("Measure", "speedometer2", "work", "Load", "Read the meter."),
        ...     Stage("Decide", "check2-circle", "result", "Rule", "Apply it."),
        ... ]
        >>> len(flowchart_layout(stages, width=6.0).blocks)
        2
    """
    count = len(stages)
    if count == 0:
        raise ValueError("a flowchart needs at least one stage")
    for stage in stages:
        if stage.kind not in KIND_ROLES:
            raise ValueError(f"unknown stage kind {stage.kind!r}; choose one of {', '.join(KIND_ROLES)}")
    for first, last, name in groups:
        if not 0 <= first <= last < count:
            raise ValueError(f"group {name!r} runs from stage {first} to {last}, but there are {count} stages")
    missing = [index for index in (exits or {}) if not 0 <= index < count]
    if missing:
        raise ValueError(f"exits name stages that do not exist: {missing}")
    named = any(name for _, _, name in groups)
    header = 0.55 if title else 0.0
    lead = FLOW_LEAD_NAMED if named else FLOW_LEAD
    tail = FLOW_TAIL + (0.08 if named else 0.0)
    body = lead + FLOW_PITCH * (count - 1) + FLOW_BREAK * len(breaks) + tail
    height = body + header
    centres: list[float] = []
    cursor = body - lead
    for index in range(count):
        cursor -= FLOW_BREAK if index in breaks else 0.0
        centres.append(cursor)
        cursor -= FLOW_PITCH
    spine = SPINE_CENTRE * width
    spine_width = SPINE_WIDTH * width
    spine_left, spine_right = spine - spine_width / 2, spine + spine_width / 2
    card_left, card_width = CARD_LEFT * width, CARD_WIDTH * width
    half = FLOW_BLOCK_HEIGHT / 2
    blocks, cards, labels, links, rules, boxes = [], [], [], [], [], []
    for index, stage in enumerate(stages):
        middle = centres[index]
        blocks.append(
            Block(
                (spine_left, middle - half, spine_width, FLOW_BLOCK_HEIGHT),
                stage.label,
                KIND_ROLES[stage.kind],
                stage.icon,
            )
        )
        cards.append(Card((card_left, middle - half, card_width, FLOW_BLOCK_HEIGHT), None))
        labels.append(Label((card_left + 0.2, middle), str(index + 1), "muted", -2.0, False, "center", "center"))
        rules.append(Rule((card_left + 0.38, middle - half * 0.7), (card_left + 0.38, middle + half * 0.7)))
        labels.append(Label((card_left + 0.5, middle + 0.07), stage.title, "ink", -2.0, True, "left", "center"))
        labels.append(Label((card_left + 0.5, middle - 0.08), stage.note, "muted", -3.0, False, "left", "center"))
        links.append(Link(((spine_right, middle), (card_left, middle))))
        if branches and index < count - 1:
            labels.append(Label((spine_right + 0.12, middle + 0.1), "Yes", "subject", -3.0, False, "center", "center"))
            labels.append(
                Label((spine + 0.12, middle - FLOW_PITCH / 2 + 0.02), "No", "muted", -3.0, False, "left", "center")
            )
        if index:
            links.append(Link(((spine, centres[index - 1] - half), (spine, middle + half))))
    for index, (first_line, second_line) in (exits or {}).items():
        middle = centres[index]
        box_left = EXIT_LEFT * width
        box_width = spine_left - box_left - EXIT_ARROW
        check_words_fit([first_line, second_line], box_width + 0.16, CAPTION_POINTS, "terminal box")
        cards.append(Card((box_left, middle - half, box_width, FLOW_BLOCK_HEIGHT), None))
        labels.append(
            Label((box_left + box_width / 2, middle + 0.06), first_line, "muted", -3.0, False, "center", "center")
        )
        labels.append(
            Label((box_left + box_width / 2, middle - 0.07), second_line, "muted", -3.0, False, "center", "center")
        )
        links.append(Link(((spine_left, middle), (box_left + box_width, middle))))
        labels.append(
            Label(
                ((spine_left + box_left + box_width) / 2, middle + 0.08), "No", "muted", -3.0, False, "center", "center"
            )
        )
        if not branches:
            labels.append(
                Label((spine + 0.12, middle - FLOW_PITCH / 2 + 0.02), "Yes", "subject", -3.0, False, "left", "center")
            )
    for first, last, name in groups:
        top = centres[first] + (GROUP_ROOM_NAMED if name else GROUP_ROOM)
        bottom = centres[last] - 0.24
        boxes.append(Group((spine_left - 0.12, bottom, spine_width + 0.24, top - bottom), name))
    return Layout(
        tuple(blocks),
        tuple(links),
        width,
        round(height, 6),
        title,
        subtitle,
        cards=tuple(cards),
        labels=tuple(labels),
        rules=tuple(rules),
        groups=tuple(boxes),
    )
