"""The bar chart: one bar per category, grouped side by side when a second column splits them."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from pweza.axes import nice_limits
from pweza.charts.annotations import Annotations, annotations, draw_levels_matplotlib, level_layers
from pweza.charts.brackets import BracketLayout, layout_brackets
from pweza.charts.preparation import ChartSetup, capitalised, column_title, first_seen, prepare
from pweza.engines.grammar import Grammar
from pweza.errors import UnsupportedFeatureError
from pweza.labels import crowded
from pweza.style import Style

GROUP_WIDTH = 0.8
TEXTURES = ("///", "\\\\\\", "xxx", "...")  # one hatch for each of at most four groups
ERROR_CAP = 0.25  # width of an error bar's cap, as a share of a category


@dataclass(frozen=True, slots=True)
class BarSpec:
    """What a bar chart draws.

    Attributes:
        category: Column of the categories.
        value: Column of the bar heights.
        by: Column splitting each category into grouped bars, or ``None``.
        categories: The values of ``category`` in order of first appearance.
        names: The values of ``by`` in order of first appearance; empty without ``by``.
        colours: One colour per name, or one colour without ``by``.
        lower: Column of the lower end of an error bar, or ``None``.
        upper: Column of the upper end of an error bar, or ``None``.
        marks: The dotted reference lines.
        texture: Whether each group also has its own hatch.
        brackets: The lines and labels joining pairs of bars, or ``None``.
    """

    category: str
    value: str
    by: str | None
    categories: list[str]
    names: list[str]
    colours: list[str]
    lower: str | None = None
    upper: str | None = None
    marks: Annotations = field(default_factory=Annotations)
    texture: bool = False
    brackets: BracketLayout | None = None


def bar(
    frame: pd.DataFrame,
    category: str,
    value: str,
    *,
    by: str | None = None,
    lower: str | None = None,
    upper: str | None = None,
    reference: float | Sequence[float] | None = None,
    texture: bool = False,
    brackets: Sequence[tuple[str, str, str]] | None = None,
    colours: Sequence[str] | None = None,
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
    """Draw ``value`` as a bar for each value of ``category``, grouped by ``by``.

    Give one row for each category, or for each category and group; bars of one group share a colour.

    Args:
        frame: The data, with one value per category and group.
        category: Column of the categories, in plotting order of first appearance.
        value: Column of the bar heights.
        by: Column whose values name the groups; at most four.
        lower: Column of the lower end of an error bar, such as the 5th percentile over folds; with ``upper``.
        upper: Column of the upper end of an error bar, such as the 95th percentile over folds; with ``lower``.
        reference: Height or heights of dotted reference lines, such as a target or zero; keep them inside the range
            of the bars.
        texture: Fill each group with its own hatch as well as its colour, so that the groups stay apart in greyscale
            and in print; matplotlib only, and it needs ``by``.
        brackets: Pairs of categories to join with a bracket and a label, each ``(first, second, label)``, such as
            ``("linear", "neural", "p = 0.01")``; brackets that overlap are stacked. The label is the caller's text, so
            the chart does not say which test gave it.
        colours: Hex colours for the groups in order of first appearance; the palette series when omitted.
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
        UnsupportedFeatureError: If only one of ``lower`` and ``upper`` is given, or ``texture`` is asked for without
            ``by`` or on a grammar engine.
        UnknownChoiceError: If the size, style or engine is not valid.
        ValueError: If a bracket names a category that is not drawn or joins a category to itself.
    """
    if (lower is None) != (upper is None):
        raise UnsupportedFeatureError("error bars need both lower and upper columns")
    if texture and not by:
        raise UnsupportedFeatureError("a texture tells groups apart, so give by")
    setup = prepare(
        frame,
        {"category": category, "value": value, "by": by, "lower": lower, "upper": upper},
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel=ylabel,
        default_horizontal=column_title(category),
        default_vertical=column_title(value),
        size=size,
        backend=backend,
        style=style,
        aspect=aspect,
        kind="bar",
        legend=bool(by),
    )
    names = first_seen(frame[by]) if by else []
    chosen = list(colours) if colours else list(setup.style.palette.categories(max(len(names), 1)))
    spec = BarSpec(
        category,
        value,
        by,
        first_seen(frame[category]),
        names,
        chosen,
        lower,
        upper,
        annotations(None, reference, None),
        texture,
        bracket_layout(frame, category, value, upper, first_seen(frame[category]), brackets),
    )
    if texture and setup.backend != "matplotlib":
        raise UnsupportedFeatureError("texture is drawn by the matplotlib engine; pass backend='matplotlib'")
    return draw_matplotlib(setup, frame, spec) if setup.backend == "matplotlib" else draw_grammar(setup, frame, spec)


def bracket_layout(
    frame: pd.DataFrame,
    category: str,
    value: str,
    upper: str | None,
    categories: list[str],
    brackets: Sequence[tuple[str, str, str]] | None,
) -> BracketLayout | None:
    """Place the brackets over the bars, or return ``None`` when there are none.

    Args:
        frame: The data.
        category: Column of the categories.
        value: Column of the bar heights.
        upper: Column of the upper ends of the error bars, or ``None``.
        categories: The categories in order of first appearance.
        brackets: Each ``(first, second, label)``, or ``None``.

    Returns:
        The layout, or ``None``.
    """
    if not brackets:
        return None
    highest = frame.groupby(frame[category].astype(str))[upper or value].max()
    return layout_brackets({name: float(highest[name]) for name in categories}, categories, brackets)


def bracket_layers(
    grammar: Grammar, setup: ChartSetup, frame: pd.DataFrame, spec: BarSpec, layout: BracketLayout
) -> list[Any]:
    """The lines, the labels and the axis that makes room for the brackets, for lets-plot or plotnine.

    Args:
        grammar: The engine's grammar.
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.
        layout: Where the brackets go.

    Returns:
        The layers and the scale, to be added to the plot one by one.
    """
    style = setup.style
    shift = 1.0 if grammar.pixels else 0.0  # lets-plot counts the categories of a discrete axis from 0
    segments = layout.segments.assign(x=layout.segments["x"] - shift, xend=layout.segments["xend"] - shift)
    labels = layout.labels.assign(x=layout.labels["x"] - shift)
    tops = frame[spec.upper or spec.value].to_numpy(dtype=float)
    limits = nice_limits(tops, [layout.top], from_zero=True)
    return [
        grammar.geom_segment(
            grammar.aes(x="x", xend="xend", y="y", yend="yend"),
            data=segments,
            color=style.palette.ink,
            size=grammar.line_size(style.context_width * 2),
        ),
        grammar.end_label(
            grammar.aes(x="x", y="y", label="text"),
            labels,
            style.palette.ink,
            style.note_size,
            style.font,
            style.palette.background,
            align="centre",
        ),
        grammar.value_axis(limits),
    ]


def draw_grammar(setup: ChartSetup, frame: pd.DataFrame, spec: BarSpec) -> Any:
    """Build the bar chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    plot_levels = level_layers(grammar, setup.style, spec.marks)
    shared = {"stat": "identity", "width": 0.7}
    if spec.by:
        plot = grammar.ggplot(frame, grammar.aes(x=spec.category, y=spec.value, fill=spec.by))
        plot = plot + grammar.geom_bar(position=grammar.position_dodge(width=GROUP_WIDTH), **shared)
        plot = plot + grammar.scale_fill_manual(values=spec.colours, limits=spec.names, labels=capitalised(spec.names))
    else:
        plot = grammar.ggplot(frame, grammar.aes(x=spec.category, y=spec.value)) + grammar.geom_bar(
            fill=spec.colours[0], **shared
        )
    for layer in plot_levels:
        plot = plot + layer
    if spec.lower and spec.upper:
        position = grammar.position_dodge(width=GROUP_WIDTH) if spec.by else "identity"
        whiskers = grammar.aes(
            x=spec.category, ymin=spec.lower, ymax=spec.upper, **({"group": spec.by} if spec.by else {})
        )
        plot = plot + grammar.geom_errorbar(
            whiskers,
            data=frame,
            position=position,
            width=ERROR_CAP,
            color=setup.style.palette.ink,
            size=grammar.line_size(setup.style.context_width * 2),
        )
    plot = plot + grammar.scale_x_discrete(limits=spec.categories, labels=capitalised(spec.categories))
    if spec.brackets is not None:
        for layer in bracket_layers(grammar, setup, frame, spec, spec.brackets):
            plot = plot + layer
    named = crowded(spec.categories, setup.width, setup.style.label_size)
    return grammar.finish(
        plot, setup.style, setup.titles, setup.width, setup.height, legend=bool(spec.by), crowded=named
    )


def draw_brackets_matplotlib(
    axes: Any, setup: ChartSetup, frame: pd.DataFrame, spec: BarSpec, layout: BracketLayout
) -> None:
    """Draw the brackets and their labels on matplotlib axes and make room for them above the bars.

    Args:
        axes: The axes to draw on; the bars are at positions counted from 0.
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.
        layout: Where the brackets go.
    """
    style = setup.style
    segments = layout.segments
    for start, end, low, high in zip(
        segments["x"].tolist(),
        segments["xend"].tolist(),
        segments["y"].tolist(),
        segments["yend"].tolist(),
        strict=True,
    ):
        axes.plot([start - 1, end - 1], [low, high], color=style.palette.ink, linewidth=style.context_width * 2)
    labels = layout.labels
    for centre, height, text in zip(labels["x"].tolist(), labels["y"].tolist(), labels["text"].tolist(), strict=True):
        axes.text(centre - 1, height, text, ha="center", va="center", fontsize=style.note_size, color=style.palette.ink)
    limits = nice_limits(frame[spec.upper or spec.value].to_numpy(dtype=float), [layout.top], from_zero=True)
    axes.set_ylim(limits.bottom, limits.top)
    axes.set_yticks(list(limits.ticks))


def draw_matplotlib(setup: ChartSetup, frame: pd.DataFrame, spec: BarSpec) -> Any:
    """Build the bar chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from pweza.engines import pyplot

    positions = np.arange(len(spec.categories))
    groups = spec.names or [""]
    width = GROUP_WIDTH / len(groups)
    with pyplot.styled_figure(setup.style, setup.width, setup.height, setup.panel) as (figure, axes):
        for index, (name, colour) in enumerate(zip(groups, spec.colours, strict=False)):
            part = frame[frame[spec.by].astype(str) == name] if spec.by else frame
            heights = (
                part.assign(key=part[spec.category].astype(str)).set_index("key")[spec.value].reindex(spec.categories)
            )
            offset = (index - (len(groups) - 1) / 2) * width
            if spec.lower and spec.upper:
                keyed = part.assign(key=part[spec.category].astype(str)).set_index("key")
                low = keyed[spec.lower].reindex(spec.categories).to_numpy()
                high = keyed[spec.upper].reindex(spec.categories).to_numpy()
                axes.errorbar(
                    positions + offset,
                    heights.to_numpy(),
                    yerr=[heights.to_numpy() - low, high - heights.to_numpy()],
                    fmt="none",
                    ecolor=setup.style.palette.ink,
                    elinewidth=setup.style.context_width * 2,
                    capsize=2,
                    zorder=3,
                )
            axes.bar(
                positions + offset,
                heights.to_numpy(),
                width=width * 0.9,
                color=colour,
                label=capitalised([name])[0] if name else None,
                hatch=TEXTURES[index % len(TEXTURES)] if spec.texture else None,
                edgecolor=setup.style.palette.background if spec.texture else None,
                linewidth=0,
            )
        axes.set_xticks(positions, capitalised(spec.categories))
        draw_levels_matplotlib(axes, setup.style, spec.marks)
        if spec.brackets is not None:
            draw_brackets_matplotlib(axes, setup, frame, spec, spec.brackets)
        pyplot.apply_titles(axes, setup.titles, setup.style)
        if spec.by:
            pyplot.legend_below(axes, len(spec.names))
    return figure
