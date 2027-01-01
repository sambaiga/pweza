"""The dumbbell chart: two values for each row joined by a line, to show a change between two conditions."""

from dataclasses import dataclass
from typing import Any

import pandas as pd

from pweza.charts.preparation import ChartSetup, capitalised, check_columns, column_title, first_seen, prepare
from pweza.engines.grammar import Grammar
from pweza.style import Style


@dataclass(frozen=True, slots=True)
class DumbbellSpec:
    """What a dumbbell chart draws.

    Attributes:
        label: Column naming each row.
        left: Column of the first value of each row, the reference condition.
        right: Column of the second value of each row, the condition of interest.
        rows: The row names, first row on top.
    """

    label: str
    left: str
    right: str
    rows: list[str]


ROW_HEIGHT = 0.3  # inches of plotting area for each row of a dumbbell
MINIMUM_HEIGHT = 1.2  # inches, so that two rows are not squashed


def dumbbell(
    frame: pd.DataFrame,
    label: str,
    left: str,
    right: str,
    *,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str = "Value",
    ylabel: str = "",
    size: str | float = "column",
    aspect: float | None = None,
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw ``left`` and ``right`` as two dots on each row of ``label``, joined by a line.

    The reference condition ``left`` is drawn in grey and the condition of interest ``right`` in the subject
    colour, so the eye reads the move from one to the other. Each dot is named in the legend by its column.

    Args:
        frame: The data, one row per label, with the two values in separate columns.
        label: Column naming each row, top to bottom in order of first appearance.
        left: Column of the reference values.
        right: Column of the values of interest.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; ``""`` hides it.
        ylabel: The vertical axis title; hidden by default, because the row names speak for themselves.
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
    check_columns(frame, {"label": label, "left": left, "right": right})
    setup = prepare(
        frame,
        {"label": label, "left": left, "right": right},
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel=ylabel,
        default_horizontal=xlabel,
        default_vertical=ylabel,
        size=size,
        backend=backend,
        style=style,
        kind="cloud",
        row_names=frame[label],
        aspect=aspect,
        plot_height=None if aspect else max(frame[label].nunique() * ROW_HEIGHT, MINIMUM_HEIGHT),
    )
    spec = DumbbellSpec(label, left, right, first_seen(frame[label]))
    return draw_matplotlib(setup, frame, spec) if setup.backend == "matplotlib" else draw_grammar(setup, frame, spec)


def draw_grammar(setup: ChartSetup, frame: pd.DataFrame, spec: DumbbellSpec) -> Any:
    """Build the dumbbell chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    palette = setup.style.palette
    long = frame.melt(id_vars=spec.label, value_vars=[spec.left, spec.right], var_name="condition", value_name="value")
    joins = grammar.aes(x=spec.left, xend=spec.right, y=spec.label, yend=spec.label)
    names = [spec.left, spec.right]
    plot = grammar.ggplot() + grammar.geom_segment(joins, data=frame, color=palette.grey, size=1.2)
    plot = plot + grammar.geom_point(
        grammar.aes(x="value", y=spec.label, color="condition"), data=long, size=grammar.point_size(4)
    )
    plot = plot + grammar.scale_color_manual(
        values=[palette.grey, palette.subject], limits=names, labels=[column_title(name) for name in names]
    )
    plot = plot + grammar.scale_y_discrete(limits=spec.rows[::-1], labels=capitalised(spec.rows[::-1]))
    return grammar.finish(plot, setup.style, setup.titles, setup.width, setup.height)


def draw_matplotlib(setup: ChartSetup, frame: pd.DataFrame, spec: DumbbellSpec) -> Any:
    """Build the dumbbell chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from pweza.engines import pyplot

    palette = setup.style.palette
    ordered = frame.assign(key=frame[spec.label].astype(str)).set_index("key").loc[spec.rows]
    positions = list(range(len(spec.rows) - 1, -1, -1))
    with pyplot.styled_figure(setup.style, setup.width, setup.height, setup.panel) as (figure, axes):
        axes.hlines(positions, ordered[spec.left], ordered[spec.right], color=palette.grey, linewidth=2, zorder=1)
        axes.scatter(ordered[spec.left], positions, s=60, color=palette.grey, label=column_title(spec.left), zorder=3)
        axes.scatter(
            ordered[spec.right], positions, s=60, color=palette.subject, label=column_title(spec.right), zorder=3
        )
        axes.set_yticks(positions, capitalised(spec.rows))
        pyplot.apply_titles(axes, setup.titles, setup.style)
        pyplot.legend_below(axes, 2)
    return figure
