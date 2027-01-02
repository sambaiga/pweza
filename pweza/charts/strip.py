"""The strip chart: every observation of each category as a dot, with the mean marked."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from pweza.charts.annotations import Annotations, annotations, draw_levels_matplotlib, level_layers
from pweza.charts.clouds import box_summary, cloud_polygons
from pweza.charts.letters import letter_rectangles, outliers
from pweza.charts.preparation import ChartSetup, capitalised, column_title, first_seen, prepare
from pweza.charts.swarm import swarm_offsets
from pweza.engines.grammar import Grammar
from pweza.errors import UnknownChoiceError, UnsupportedFeatureError
from pweza.style import Style

JITTER = 0.18
RAIN_SPAN = (0.1, 0.32)  # where the dots sit to the right of a category when clouds are drawn
BOX_OFFSET = 0.02  # the box sits between the cloud and the rain when both are drawn
CLOUD_TINT = 0.6  # share of white in the fill of a cloud
MEAN_HALF_WIDTH = 0.3
DODGE_WIDTH = 0.8  # room of one category shared by its groups when ``by`` is given, in category units
DODGE_JITTER = 0.4  # scatter of the dots of a group, as a share of the width of its slot
SWARM_HALF_WIDTH = 0.36  # the furthest a dot of a swarm sits from its category, when there is no second category
DODGE_MEAN = 0.45  # half width of the bar at a mean, as a share of the width of a slot


@dataclass(frozen=True, slots=True)
class StripSpec:
    """What a strip chart draws.

    Attributes:
        group: Column of the categories.
        value: Column of the observations.
        categories: The values of ``group`` in order of first appearance.
        seed: Seed of the horizontal scatter of the dots.
        marks: The dotted reference lines.
        clouds: Whether a half density is drawn beside each category and the dots move to its other side.
        boxes: Whether a box of the quartiles replaces the bar at the mean.
        by: Column of a second category drawn side by side within each category, or ``None``.
        names: The values of ``by`` in order of first appearance; empty without ``by``.
        colours: One colour for each name.
        swarm: Whether the dots are placed so that none overlaps another, in place of a random scatter.
        letters: Whether the boxes are letter-value boxes nested towards the tails, not the box of the quartiles.
        points: Whether the dots are drawn; without them the boxes show the observations beyond their reach.
    """

    group: str
    value: str
    categories: list[str]
    seed: int
    marks: Annotations = field(default_factory=Annotations)
    clouds: bool = False
    boxes: bool = False
    by: str | None = None
    names: list[str] = field(default_factory=list)
    colours: list[str] = field(default_factory=list)
    swarm: bool = False
    letters: bool = False
    points: bool = True

    @property
    def slot(self) -> float:
        """The width of the room of one group within a category; the whole of the category without ``by``."""
        return DODGE_WIDTH / len(self.names) if self.names else 1.0


def jittered_positions(frame: pd.DataFrame, spec: StripSpec) -> pd.DataFrame:
    """Each observation's horizontal position: its group's place in its category, plus a seeded scatter.

    Args:
        frame: The data.
        spec: What to draw.

    Returns:
        A frame with ``position`` (the category index from 1), ``centre`` (where the group of the observation sits
        in its category, equal to ``position`` without ``by``), ``scattered`` (centre plus scatter), ``y`` and
        ``group`` (the value of ``by``, or an empty string).

    Examples:
        >>> spec = StripSpec("model", "error", ["a", "b"], 0)
        >>> jittered_positions(pd.DataFrame({"model": ["a", "b"], "error": [1.0, 2.0]}), spec)["position"].tolist()
        [1, 2]
    """
    index = {name: number for number, name in enumerate(spec.categories, start=1)}
    position = frame[spec.group].astype(str).map(index).to_numpy()
    if spec.by:
        slots = {name: number for number, name in enumerate(spec.names)}
        offset = (frame[spec.by].astype(str).map(slots).to_numpy() - (len(spec.names) - 1) / 2) * spec.slot
        low, high = -DODGE_JITTER * spec.slot, DODGE_JITTER * spec.slot
        group = frame[spec.by].astype(str).to_numpy()
    else:
        offset = np.zeros(len(frame))
        low, high = RAIN_SPAN if spec.clouds else (-JITTER, JITTER)
        group = np.full(len(frame), "")
    scatter = np.random.default_rng(spec.seed).uniform(low, high, len(frame))
    if spec.swarm:
        scatter = swarm_scatter(frame[spec.value].to_numpy(dtype=float), (position, group), (low, high))
    return pd.DataFrame(
        {
            "position": position,
            "centre": position + offset,
            "scattered": position + offset + scatter,
            "y": frame[spec.value].to_numpy(),
            "group": group,
        }
    )


def swarm_scatter(heights: np.ndarray, keys: tuple[np.ndarray, np.ndarray], reach: tuple[float, float]) -> np.ndarray:
    """The sideways position of each dot of a swarm, group by group, inside the room that a scatter would use.

    Args:
        heights: The observations.
        keys: The category position and the group of each observation; a swarm is placed for each pair.
        reach: The lowest and highest sideways position a scatter would give, which bound the swarm.

    Returns:
        The sideways position of each dot, relative to its group's place in its category.
    """
    low, high = reach
    spread = float(np.ptp(heights)) or 1.0
    half = (high - low) / 2 if high - low < 2 * SWARM_HALF_WIDTH else SWARM_HALF_WIDTH
    scatter = np.zeros(len(heights))
    for indices in (
        pd.DataFrame({"position": keys[0], "group": keys[1]}).groupby(["position", "group"]).indices.values()
    ):
        scatter[indices] = (low + high) / 2 + swarm_offsets(heights[indices], half, spread)
    return scatter


def strip(
    frame: pd.DataFrame,
    group: str,
    value: str,
    *,
    by: str | None = None,
    seed: int = 0,
    reference: float | Sequence[float] | None = None,
    clouds: bool = False,
    boxes: bool | str = False,
    swarm: bool = False,
    points: bool = True,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str | None = None,
    ylabel: str | None = None,
    size: str | float = "column",
    aspect: float | None = None,
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw each observation of ``value`` as a dot above its category in ``group``, with a bar at each mean.

    The dots are grey context and the means are in the highlight colour, so the eye goes to the comparison.
    The dots are scattered sideways with a seeded generator, so a figure is identical on every run. With ``clouds``
    and ``boxes`` together the figure is a raincloud: the density, the box and the rain of dots.

    Args:
        frame: The data, one row per observation.
        group: Column of the categories, left to right in order of first appearance.
        value: Column of the observations.
        by: Column of a second category, drawn side by side within each category in its own colour with a legend
            under the axis; not with ``clouds``.
        seed: Seed of the sideways scatter.
        reference: Height or heights of dotted reference lines, such as zero or a target; keep them inside the range
            of the data.
        clouds: Draw a half density to the left of each category and the dots to its right, so that the shape of
            the distribution and every observation show together.
        boxes: Draw the median and the quartiles as a box with whiskers in place of the bar at the mean; ``"letters"``
            draws letter-value boxes instead, nested into the tails, for a large sample.
        swarm: Place the dots beside one another so that none overlaps another, which shows the density of the
            values and every observation without a random scatter.
        points: Draw the dots; ``False`` leaves the boxes and the observations beyond them, and needs ``boxes``.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; the capitalised column name by default, ``""`` to hide it.
        ylabel: The vertical axis title; the capitalised column name by default, ``""`` to hide it.
        size: A size name (``"column"``, ``"two_thirds"``, ``"half"``, ``"third"``, ``"slide"`` or ``"phone"``) or
            a fraction of the text width.
        aspect: Width over height of the plotting area; the style's aspect for this chart when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        UnsupportedFeatureError: If ``by`` is combined with ``clouds``, letter-value boxes with ``clouds``, or
            ``points=False`` is given without ``boxes``.
        UnknownChoiceError: If the size, style or engine is not valid.
    """
    if boxes not in (True, False, "letters"):
        raise UnknownChoiceError("boxes", str(boxes), ("True", "False", "letters"))
    if by and clouds:
        raise UnsupportedFeatureError("a cloud is drawn for one group at a time: drop by, or drop clouds")
    if boxes == "letters" and clouds:
        raise UnsupportedFeatureError("letter-value boxes and clouds both show the shape: drop one")
    if not points and not boxes:
        raise UnsupportedFeatureError("without points there is nothing to draw: give boxes")
    setup = prepare(
        frame,
        {"group": group, "value": value, "by": by},
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel=ylabel,
        default_horizontal=column_title(group),
        default_vertical=column_title(value),
        size=size,
        backend=backend,
        style=style,
        aspect=aspect,
        kind="strip",
        legend=bool(by),
    )
    names = first_seen(frame[by]) if by else []
    chosen = list(setup.style.palette.categories(len(names))) if names else []
    spec = StripSpec(
        group,
        value,
        first_seen(frame[group]),
        seed,
        annotations(None, reference, None),
        clouds,
        bool(boxes),
        by,
        names,
        chosen,
        swarm,
        boxes == "letters",
        points,
    )
    return draw_matplotlib(setup, frame, spec) if setup.backend == "matplotlib" else draw_grammar(setup, frame, spec)


def summaries(dots: pd.DataFrame, spec: StripSpec) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The mean and the box summary of each group of each category.

    Args:
        dots: The observations with their ``centre``, ``group`` and ``y``.
        spec: What to draw.

    Returns:
        The means, with ``centre``, ``group``, ``y``, ``left`` and ``right``, and the boxes, with ``centre``,
        ``key`` (the place of the group before any shift), ``group``, ``low``, ``high``, ``first``, ``third`` and
        ``median``.
    """
    half = DODGE_MEAN * spec.slot if spec.by else MEAN_HALF_WIDTH
    means = dots.groupby(["centre", "group"], as_index=False)["y"].mean()
    means = means.assign(left=means["centre"] - half, right=means["centre"] + half)
    boxes = box_summary(dots["centre"], dots["y"]).rename(columns={"position": "centre"})
    shift = BOX_OFFSET if spec.clouds else 0.0
    groups = dots.drop_duplicates("centre").set_index("centre")["group"]
    boxes = boxes.assign(group=boxes["centre"].map(groups), key=boxes["centre"], centre=boxes["centre"] + shift)
    return means, boxes


def box_layers(grammar: Grammar, setup: ChartSetup, boxes: pd.DataFrame, spec: StripSpec) -> list[Any]:
    """The whiskers, the box of the quartiles and the median of each group, for lets-plot or plotnine.

    Args:
        grammar: The engine's grammar.
        setup: Style, engine, size and titles.
        boxes: The box summary of :func:`summaries`.
        spec: What to draw; with ``by`` the box takes the colour of its group.

    Returns:
        The layers, to be added to the plot one by one.
    """
    palette = setup.style.palette
    body = {"color": palette.ink} if not spec.by else {}
    mapping = {"color": "group"} if spec.by else {}
    return [
        grammar.geom_segment(
            grammar.aes(x="centre", xend="centre", y="low", yend="high"), data=boxes, color=palette.ink, size=0.5
        ),
        grammar.geom_segment(
            grammar.aes(x="centre", xend="centre", y="first", yend="third", **mapping), data=boxes, size=3.2, **body
        ),
        grammar.geom_point(
            grammar.aes(x="centre", y="median"), data=boxes, color="white", size=grammar.point_size(2.0)
        ),
    ]


def dot_layers(grammar: Grammar, setup: ChartSetup, dots: pd.DataFrame, spec: StripSpec) -> list[Any]:
    """The dots, in grey, or in the colour of their group with the scale that makes the legend.

    Args:
        grammar: The engine's grammar.
        setup: Style, engine, size and titles.
        dots: The observations with their ``scattered``, ``y`` and ``group``.
        spec: What to draw.

    Returns:
        The layers, to be added to the plot one by one.
    """
    palette = setup.style.palette
    if not spec.by:
        return [
            grammar.geom_point(
                grammar.aes(x="scattered", y="y"),
                data=dots,
                color=palette.grey_dark,
                size=grammar.point_size(2.2),
                alpha=0.8,
            )
        ]
    return [
        grammar.geom_point(
            grammar.aes(x="scattered", y="y", color="group"), data=dots, size=grammar.point_size(2.2), alpha=0.8
        ),
        grammar.scale_color_manual(values=spec.colours, limits=spec.names, labels=capitalised(spec.names)),
    ]


def letter_boxes(dots: pd.DataFrame, setup: ChartSetup, spec: StripSpec) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The letter-value boxes with the colour of each, and the observations beyond them.

    Args:
        dots: The observations with their ``centre``, ``group`` and ``y``.
        setup: Style, engine, size and titles.
        spec: What to draw.

    Returns:
        The boxes of :func:`pweza.charts.letters.letter_rectangles` with a ``fill`` column, and the outliers.
    """
    half = DODGE_MEAN * spec.slot if spec.by else MEAN_HALF_WIDTH
    boxes = letter_rectangles(dots, half)
    shade = dict(zip(spec.names, spec.colours, strict=True))
    palette = setup.style.palette
    fills = [
        palette.wash(shade.get(name, palette.subject), share)
        for name, share in zip(boxes["group"], boxes["share"], strict=True)
    ]
    return boxes.assign(fill=fills), outliers(dots, boxes)


def letter_layers(grammar: Grammar, setup: ChartSetup, boxes: pd.DataFrame) -> list[Any]:
    """The nested letter-value boxes, widest first, with a white dot at each median, for lets-plot or plotnine.

    Args:
        grammar: The engine's grammar.
        setup: Style, engine, size and titles.
        boxes: The boxes of :func:`letter_boxes`.

    Returns:
        The layers, to be added to the plot one by one.
    """
    layers = []
    kinds = boxes[["level", "fill"]].drop_duplicates().sort_values("level")
    for level, fill in zip(kinds["level"].tolist(), kinds["fill"].tolist(), strict=True):
        part = boxes[(boxes["level"] == level) & (boxes["fill"] == fill)]
        layers.append(
            grammar.geom_rect(
                grammar.aes(xmin="left", xmax="right", ymin="low", ymax="high"), data=part, fill=fill, size=0
            )
        )
    medians = boxes.drop_duplicates("centre")
    layers.append(
        grammar.geom_point(
            grammar.aes(x="centre", y="median"), data=medians, color="white", size=grammar.point_size(2.0)
        )
    )
    return layers


def draw_letters_matplotlib(axes: Any, boxes: pd.DataFrame) -> None:
    """Draw the nested letter-value boxes, widest first, with a white dot at each median, on matplotlib axes.

    Args:
        axes: The axes to draw on.
        boxes: The boxes of :func:`letter_boxes`.
    """
    from matplotlib.patches import Rectangle

    ordered = boxes.sort_values("level")
    columns = [ordered[name].tolist() for name in ("left", "low", "right", "high", "fill")]
    for left, low, right, high, fill in zip(*columns, strict=True):
        axes.add_patch(Rectangle((left, low), right - left, high - low, facecolor=fill, linewidth=0))
    medians = boxes.drop_duplicates("centre")
    axes.scatter(medians["centre"], medians["median"], s=16, color="white", zorder=3)


def outside_whiskers(dots: pd.DataFrame, boxes: pd.DataFrame) -> pd.DataFrame:
    """The observations beyond the whiskers of the box of their group.

    Args:
        dots: The observations, with ``centre`` and ``y``.
        boxes: The box summary of :func:`summaries`.

    Returns:
        The rows of ``dots`` below the lower whisker or above the upper whisker of their group.
    """
    edges = boxes.set_index("key")[["low", "high"]]
    joined = dots.join(edges, on="centre")
    return dots[(joined["y"] < joined["low"]) | (joined["y"] > joined["high"])]


def parts(dots: pd.DataFrame, setup: ChartSetup, spec: StripSpec) -> dict[str, pd.DataFrame]:
    """What the chart draws besides the clouds: the means, the boxes, the letter-value boxes and the dots shown.

    Args:
        dots: The observations with their ``centre``, ``group`` and ``y``.
        setup: Style, engine, size and titles.
        spec: What to draw.

    Returns:
        ``means``, ``boxes``, ``nested`` (empty without letter-value boxes) and ``shown``, the dots to draw: all of
        them, or with ``points=False`` only those beyond the boxes.
    """
    means, boxes = summaries(dots, spec)
    nested, beyond = letter_boxes(dots, setup, spec) if spec.letters else (dots.iloc[:0], dots.iloc[:0])
    shown = dots if spec.points else beyond if spec.letters else outside_whiskers(dots, boxes)
    return {"means": means, "boxes": boxes, "nested": nested, "shown": shown}


def draw_grammar(setup: ChartSetup, frame: pd.DataFrame, spec: StripSpec) -> Any:
    """Build the strip chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    palette = setup.style.palette
    dots = jittered_positions(frame, spec)
    drawn = parts(dots, setup, spec)
    plot = grammar.ggplot()
    for layer in level_layers(grammar, setup.style, spec.marks):
        plot = plot + layer
    if spec.clouds:
        plot = plot + grammar.geom_polygon(
            grammar.aes(x="x", y="y", group="position"),
            data=cloud_polygons(dots["position"], dots["y"]),
            fill=palette.role_tint("subject", CLOUD_TINT),
            color=palette.subject,
            size=0.4,
        )
    if spec.letters:
        for layer in letter_layers(grammar, setup, drawn["nested"]):
            plot = plot + layer
    if len(drawn["shown"]):
        for layer in dot_layers(grammar, setup, drawn["shown"], spec):
            plot = plot + layer
    if spec.boxes and not spec.letters:
        for layer in box_layers(grammar, setup, drawn["boxes"], spec):
            plot = plot + layer
    elif not spec.letters:
        mapping = {"color": "group"} if spec.by else {}
        body = {} if spec.by else {"color": palette.highlight}
        plot = plot + grammar.geom_segment(
            grammar.aes(x="left", xend="right", y="y", yend="y", **mapping), data=drawn["means"], size=1.6, **body
        )
    plot = plot + grammar.scale_x_continuous(
        breaks=list(range(1, len(spec.categories) + 1)), labels=capitalised(spec.categories)
    )
    return grammar.finish(plot, setup.style, setup.titles, setup.width, setup.height, legend=bool(spec.by))


def draw_boxes_matplotlib(axes: Any, setup: ChartSetup, boxes: pd.DataFrame, spec: StripSpec) -> None:
    """Draw the whiskers, the box of the quartiles and the median of each group on matplotlib axes.

    Args:
        axes: The axes to draw on.
        setup: Style, engine, size and titles.
        boxes: The box summary of :func:`summaries`.
        spec: What to draw; with ``by`` the box takes the colour of its group.
    """
    palette = setup.style.palette
    shade = dict(zip(spec.names, spec.colours, strict=True))
    colours = [shade[name] for name in boxes["group"]] if spec.by else palette.ink
    centre = boxes["centre"].to_numpy()
    axes.vlines(centre, boxes["low"], boxes["high"], color=palette.ink, linewidth=0.8)
    axes.vlines(centre, boxes["first"], boxes["third"], color=colours, linewidth=4.5)
    axes.scatter(centre, boxes["median"], s=16, color="white", zorder=3)


def draw_matplotlib(setup: ChartSetup, frame: pd.DataFrame, spec: StripSpec) -> Any:
    """Build the strip chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from pweza.engines import pyplot

    palette = setup.style.palette
    dots = jittered_positions(frame, spec)
    drawn = parts(dots, setup, spec)
    shade = dict(zip(spec.names, spec.colours, strict=True))
    with pyplot.styled_figure(setup.style, setup.width, setup.height, setup.panel) as (figure, axes):
        if spec.clouds:
            for _, outline in cloud_polygons(dots["position"], dots["y"]).groupby("position"):
                axes.fill(
                    outline["x"],
                    outline["y"],
                    facecolor=palette.role_tint("subject", CLOUD_TINT),
                    edgecolor=palette.subject,
                    linewidth=0.8,
                )
        if spec.letters:
            draw_letters_matplotlib(axes, drawn["nested"])
        for name in spec.names or [""]:
            part = drawn["shown"][drawn["shown"]["group"] == name]
            colour = shade.get(name, palette.grey_dark)
            axes.scatter(
                part["scattered"],
                part["y"],
                s=14,
                color=colour,
                alpha=0.8,
                label=capitalised([name])[0] if name else None,
            )
        if spec.boxes and not spec.letters:
            draw_boxes_matplotlib(axes, setup, drawn["boxes"], spec)
        elif not spec.letters:
            means = drawn["means"]
            colours = [shade[name] for name in means["group"]] if spec.by else palette.highlight
            axes.hlines(means["y"].to_numpy(), means["left"], means["right"], color=colours, linewidth=2.5)
        axes.set_xticks(range(1, len(spec.categories) + 1), capitalised(spec.categories))
        draw_levels_matplotlib(axes, setup.style, spec.marks)
        pyplot.apply_titles(axes, setup.titles, setup.style)
        if spec.by:
            pyplot.legend_below(axes, len(spec.names))
    return figure
