"""The strip chart: every observation of each category as a dot, with the mean marked."""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from pweza.charts.preparation import ChartSetup, capitalised, column_title, first_seen, prepare
from pweza.engines.grammar import Grammar
from pweza.style import Style

JITTER = 0.18
MEAN_HALF_WIDTH = 0.3


@dataclass(frozen=True, slots=True)
class StripSpec:
    """What a strip chart draws.

    Attributes:
        x: Column of the categories.
        y: Column of the observations.
        categories: The values of ``x`` in order of first appearance.
        seed: Seed of the horizontal scatter of the dots.
    """

    x: str
    y: str
    categories: list[str]
    seed: int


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
    position = frame[spec.x].astype(str).map(index)
    scatter = np.random.default_rng(spec.seed).uniform(-JITTER, JITTER, len(frame))
    return pd.DataFrame(
        {"position": position.to_numpy(), "scattered": position.to_numpy() + scatter, "y": frame[spec.y].to_numpy()}
    )


def strip(
    frame: pd.DataFrame,
    x: str,
    y: str,
    *,
    seed: int = 0,
    title: str | None = None,
    xlabel: str | None = None,
    ylabel: str | None = None,
    size: str = "column",
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw each observation of ``y`` as a dot above its category in ``x``, with a bar at each mean.

    The dots are grey context and the means are in the highlight colour, so the eye goes to the comparison.
    The dots are scattered sideways with a seeded generator, so a figure is identical on every run.

    Args:
        frame: The data, one row per observation.
        x: Column of the categories, left to right in order of first appearance.
        y: Column of the observations.
        seed: Seed of the sideways scatter.
        title: The figure title.
        xlabel: The horizontal axis title; the capitalised column name by default, ``""`` to hide it.
        ylabel: The vertical axis title; the capitalised column name by default, ``""`` to hide it.
        size: ``"column"``, ``"half"``, ``"slide"`` or ``"phone"``.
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
        {"x": x, "y": y},
        title=title,
        xlabel=xlabel,
        ylabel=ylabel,
        default_x=column_title(x),
        default_y=column_title(y),
        size=size,
        backend=backend,
        style=style,
    )
    spec = StripSpec(x, y, first_seen(frame[x]), seed)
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
        .assign(left=lambda m: m["position"] - MEAN_HALF_WIDTH, right=lambda m: m["position"] + MEAN_HALF_WIDTH)
    )
    plot = grammar.ggplot() + grammar.geom_point(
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
    with pyplot.styled_figure(setup.style, setup.width, setup.height) as (figure, axes):
        axes.scatter(dots["scattered"], dots["y"], s=14, color=palette.grey_dark, alpha=0.8)
        axes.hlines(
            means.to_numpy(),
            means.index - MEAN_HALF_WIDTH,
            means.index + MEAN_HALF_WIDTH,
            color=palette.highlight,
            linewidth=2.5,
        )
        axes.set_xticks(range(1, len(spec.categories) + 1), capitalised(spec.categories))
        pyplot.apply_titles(axes, setup.titles)
    return figure
