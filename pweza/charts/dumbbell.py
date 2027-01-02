"""The dumbbell chart: two values for each row joined by a line, to show a change between two conditions."""

from collections.abc import Sequence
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
        others: Columns of further values drawn as dots after ``right``.
        colours: One colour for each of ``left``, ``right`` and ``others``, in that order.
    """

    label: str
    left: str
    right: str
    rows: list[str]
    others: tuple[str, ...] = ()
    colours: tuple[str, ...] = ()

    @property
    def values(self) -> tuple[str, ...]:
        """The columns drawn as dots, in the order of their colours."""
        return (self.left, self.right, *self.others)


ROW_HEIGHT = 0.3  # inches of plotting area for each row of a dumbbell
MINIMUM_HEIGHT = 1.2  # inches, so that two rows are not squashed
MOST_CONDITIONS = 4  # a categorical figure draws at most four categories


def dumbbell(
    frame: pd.DataFrame,
    label: str,
    left: str,
    right: str,
    *,
    others: Sequence[str] = (),
    colours: Sequence[str] | None = None,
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
    colour, so the eye reads the move from one to the other. Each dot is named in the legend by its column. Give
    ``others`` to draw further conditions on the same row, in the highlight colour and then in ink; the line spans
    the smallest to the largest value of the row.

    Args:
        frame: The data, one row per label, with the two values in separate columns.
        label: Column naming each row, top to bottom in order of first appearance.
        left: Column of the reference values.
        right: Column of the values of interest.
        others: Columns of further conditions, at most two, drawn as dots after ``right``.
        colours: One hex colour for each of ``left``, ``right`` and ``others``, in that order, when the roles of the
            palette do not fit the conditions; the palette roles when omitted.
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
        ValueError: If more than four conditions are given, or ``colours`` does not have one colour for each.
    """
    further = {f"other {number}": column for number, column in enumerate(others, 1)}
    check_columns(frame, {"label": label, "left": left, "right": right, **further})
    conditions = 2 + len(others)
    if conditions > MOST_CONDITIONS:
        raise ValueError(f"a dumbbell draws at most {MOST_CONDITIONS} conditions, not {conditions}")
    if colours is not None and len(colours) != conditions:
        raise ValueError(f"colours needs {conditions} colours, one for each condition, not {len(colours)}")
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
    palette = setup.style.palette
    roles = (palette.grey, palette.subject, palette.highlight, palette.ink)[:conditions]
    spec = DumbbellSpec(label, left, right, first_seen(frame[label]), tuple(others), tuple(colours or roles))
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
    names = list(spec.values)
    long = frame.melt(id_vars=spec.label, value_vars=names, var_name="condition", value_name="value")
    spans = frame.assign(span_start=frame[names].min(axis=1), span_end=frame[names].max(axis=1))
    joins = grammar.aes(x="span_start", xend="span_end", y=spec.label, yend=spec.label)
    plot = grammar.ggplot() + grammar.geom_segment(joins, data=spans, color=palette.grey, size=1.2)
    plot = plot + grammar.geom_point(
        grammar.aes(x="value", y=spec.label, color="condition"), data=long, size=grammar.point_size(4)
    )
    plot = plot + grammar.scale_color_manual(
        values=list(spec.colours), limits=names, labels=[column_title(name) for name in names]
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
        spread = ordered[list(spec.values)]
        axes.hlines(positions, spread.min(axis=1), spread.max(axis=1), color=palette.grey, linewidth=2, zorder=1)
        for name, colour in zip(spec.values, spec.colours, strict=True):
            axes.scatter(ordered[name], positions, s=60, color=colour, label=column_title(name), zorder=3)
        axes.set_yticks(positions, capitalised(spec.rows))
        pyplot.apply_titles(axes, setup.titles, setup.style)
        pyplot.legend_below(axes, len(spec.values))
    return figure
