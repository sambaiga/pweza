"""The strip chart: every observation of each category as a dot, with the mean marked."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from pweza.charts.annotations import Annotations, annotations, draw_levels_matplotlib, level_layers
from pweza.charts.preparation import ChartSetup, capitalised, column_title, first_seen, prepare
from pweza.engines.grammar import Grammar
from pweza.style import Style

JITTER = 0.18
MEAN_HALF_WIDTH = 0.3


@dataclass(frozen=True, slots=True)
class StripSpec:
    """What a strip chart draws.

    Attributes:
        group: Column of the categories.
        value: Column of the observations.
        categories: The values of ``group`` in order of first appearance.
        seed: Seed of the horizontal scatter of the dots.
        marks: The dotted reference lines.
    """

    group: str
    value: str
    categories: list[str]
    seed: int
    marks: Annotations = field(default_factory=Annotations)


def jittered_positions(frame: pd.DataFrame, spec: StripSpec) -> pd.DataFrame:
    """Each observation's horizontal position: its category's index from 1, plus a seeded scatter.

    Args:
        frame: The data.
        spec: What to draw.

    Returns:
        A frame with ``position`` (the category index from 1), ``scattered`` (position plus scatter) and ``y``.

    Examples:
        >>> spec = StripSpec("model", "error", ["a", "b"], 0)
        >>> jittered_positions(pd.DataFrame({"model": ["a", "b"], "error": [1.0, 2.0]}), spec)["position"].tolist()
        [1, 2]
    """
    index = {name: number for number, name in enumerate(spec.categories, start=1)}
    position = frame[spec.group].astype(str).map(index)
    scatter = np.random.default_rng(spec.seed).uniform(-JITTER, JITTER, len(frame))
    return pd.DataFrame(
        {"position": position.to_numpy(), "scattered": position.to_numpy() + scatter, "y": frame[spec.value].to_numpy()}
    )


def strip(
    frame: pd.DataFrame,
    group: str,
    value: str,
    *,
    seed: int = 0,
    reference: float | Sequence[float] | None = None,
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
    The dots are scattered sideways with a seeded generator, so a figure is identical on every run.

    Args:
        frame: The data, one row per observation.
        group: Column of the categories, left to right in order of first appearance.
        value: Column of the observations.
        seed: Seed of the sideways scatter.
        reference: Height or heights of dotted reference lines, such as zero or a target; keep them inside the range
            of the data.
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
        UnknownChoiceError: If the size, style or engine is not valid.
    """
    setup = prepare(
        frame,
        {"group": group, "value": value},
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
    )
    spec = StripSpec(group, value, first_seen(frame[group]), seed, annotations(None, reference, None))
    return draw_matplotlib(setup, frame, spec) if setup.backend == "matplotlib" else draw_grammar(setup, frame, spec)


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
    means = (
        dots.groupby("position", as_index=False)["y"]
        .mean()
        .assign(
            left=lambda summary: summary["position"] - MEAN_HALF_WIDTH,
            right=lambda summary: summary["position"] + MEAN_HALF_WIDTH,
        )
    )
    plot = grammar.ggplot()
    for layer in level_layers(grammar, setup.style, spec.marks):
        plot = plot + layer
    plot = plot + grammar.geom_point(
        grammar.aes(x="scattered", y="y"), data=dots, color=palette.grey_dark, size=grammar.point_size(2.2), alpha=0.8
    )
    plot = plot + grammar.geom_segment(
        grammar.aes(x="left", xend="right", y="y", yend="y"), data=means, color=palette.highlight, size=1.6
    )
    plot = plot + grammar.scale_x_continuous(
        breaks=list(range(1, len(spec.categories) + 1)), labels=capitalised(spec.categories)
    )
    return grammar.finish(plot, setup.style, setup.titles, setup.width, setup.height, legend=False)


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
    means = dots.groupby("position")["y"].mean()
    with pyplot.styled_figure(setup.style, setup.width, setup.height, setup.panel) as (figure, axes):
        axes.scatter(dots["scattered"], dots["y"], s=14, color=palette.grey_dark, alpha=0.8)
        axes.hlines(
            means.to_numpy(),
            means.index - MEAN_HALF_WIDTH,
            means.index + MEAN_HALF_WIDTH,
            color=palette.highlight,
            linewidth=2.5,
        )
        axes.set_xticks(range(1, len(spec.categories) + 1), capitalised(spec.categories))
        draw_levels_matplotlib(axes, setup.style, spec.marks)
        pyplot.apply_titles(axes, setup.titles, setup.style)
    return figure
