"""The significance matrix: for each pair of methods, whether one is better, worse or not distinguishable."""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from pweza.charts.preparation import ChartSetup, capitalised, check_columns, first_seen, prepare
from pweza.colour import contrast_ratio
from pweza.engines.grammar import Grammar
from pweza.style import Style

BETTER = "better"
WORSE = "worse"
UNDECIDED = "undecided"
BETTER_TINT = 0.55  # the share of white in a tile where the row method is better
WORSE_TINT = 0.55
MINIMUM_P = 0.001


@dataclass(frozen=True, slots=True)
class MatrixSpec:
    """What a significance matrix draws.

    Attributes:
        row: Column of the row methods.
        column: Column of the column methods.
        rows: The row methods in order.
        columns: The column methods in order.
        verdicts: The verdict of each tile, ``better``, ``worse`` or ``undecided``, in the order of the frame.
        fills: The colour of each tile, in the order of the frame.
        texts: The text printed on each tile, in the order of the frame.
        inks: The colour of each text, in the order of the frame.
    """

    row: str
    column: str
    rows: list[str]
    columns: list[str]
    verdicts: list[str]
    fills: list[str]
    texts: list[str]
    inks: list[str]


def p_text(value: float) -> str:
    """A p-value as printed on a tile: three decimals, and ``<0.001`` below that.

    Args:
        value: The p-value.

    Returns:
        The text; ``n/a`` for a test that could not be run.

    Examples:
        >>> p_text(0.0234), p_text(0.0004), p_text(1.0), p_text(float("nan"))
        ('0.023', '<0.001', '1.000', 'n/a')
    """
    if np.isnan(value):
        return "n/a"
    return f"<{MINIMUM_P:.3f}" if value < MINIMUM_P else f"{value:.3f}"


def verdict(p_value: float, effect: float, level: float, lower_is_better: bool) -> str:
    """Whether the row method is better, worse or not distinguishable from the column method.

    Args:
        p_value: The adjusted p-value of the test of the pair.
        effect: The row method's score minus the column method's; its sign is the direction.
        level: The significance level.
        lower_is_better: Whether a lower score is better, as for an error.

    Returns:
        ``"better"``, ``"worse"`` or ``"undecided"``.

    Examples:
        >>> verdict(0.01, -2.0, 0.05, True), verdict(0.01, 2.0, 0.05, True), verdict(0.3, -2.0, 0.05, True)
        ('better', 'worse', 'undecided')
    """
    if not p_value < level or effect == 0:
        return UNDECIDED
    return BETTER if (effect < 0) == lower_is_better else WORSE


def significance(
    frame: pd.DataFrame,
    row: str,
    column: str,
    p_value: str,
    effect: str,
    *,
    level: float = 0.05,
    lower_is_better: bool = True,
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
    """Draw, for each pair of methods, whether the row method is significantly better or worse than the column method.

    A tile where the row method is significantly better is blue, one where it is significantly worse is orange, and a
    pair that cannot be told apart is light grey, so the direction is read from the colour and the evidence from the
    printed adjusted p-value. The diagonal, a method against itself, is left empty. The colours carry the verdict only
    with the caption that names them: blue is better, orange worse, grey no difference.

    Args:
        frame: One row for each ordered pair of methods.
        row: Column of the row methods, top to bottom in order of first appearance.
        column: Column of the column methods, left to right in order of first appearance.
        p_value: Column of the adjusted p-values.
        effect: Column of the row method's score minus the column method's; only its sign is used.
        level: The significance level.
        lower_is_better: Whether a lower score is better, as for an error; ``False`` for a skill or a coverage.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; ``""`` to hide it; none by default.
        ylabel: The vertical axis title; ``""`` to hide it; none by default.
        size: A size name or a fraction of the text width.
        aspect: Width over height of the plotting area; square when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        ValueError: If ``level`` is not between 0 and 1.
    """
    if not 0 < level < 1:
        raise ValueError(f"the significance level must be between 0 and 1, got {level}")
    check_columns(frame, {"row": row, "column": column, "p_value": p_value, "effect": effect})
    setup = prepare(
        frame,
        {"row": row, "column": column, "p_value": p_value, "effect": effect},
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel if xlabel is not None else "",
        ylabel=ylabel if ylabel is not None else "",
        default_horizontal="",
        default_vertical="",
        size=size,
        backend=backend,
        style=style,
        aspect=aspect or 1.0,
        row_names=frame[row],
    )
    palette = setup.style.palette
    verdicts = [
        verdict(float(p), float(shift), level, lower_is_better)
        for p, shift in zip(frame[p_value], frame[effect], strict=True)
    ]
    colours = {
        BETTER: palette.wash(palette.subject, BETTER_TINT),
        WORSE: palette.wash(palette.highlight, WORSE_TINT),
        UNDECIDED: palette.grey,
    }
    fills = [colours[item] for item in verdicts]
    inks = [
        palette.ink
        if contrast_ratio(palette.ink, fill) >= contrast_ratio(palette.background, fill)
        else palette.background
        for fill in fills
    ]
    spec = MatrixSpec(
        row,
        column,
        first_seen(frame[row]),
        first_seen(frame[column]),
        verdicts,
        fills,
        [p_text(float(p)) for p in frame[p_value]],
        inks,
    )
    shown = frame.assign(
        row_key=frame[row].astype(str),
        column_key=frame[column].astype(str),
        verdict=verdicts,
        fill=fills,
        text=spec.texts,
        ink=inks,
    )
    same = shown["row_key"] == shown["column_key"]
    shown = shown.assign(text=np.where(same, "", shown["text"]), fill=np.where(same, palette.background, shown["fill"]))
    return draw_matplotlib(setup, shown, spec) if setup.backend == "matplotlib" else draw_grammar(setup, shown, spec)


def draw_grammar(setup: ChartSetup, shown: pd.DataFrame, spec: MatrixSpec) -> Any:
    """Build the significance matrix with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        shown: The tiles with their key columns, fill, text and ink.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    palette = setup.style.palette
    plot = grammar.ggplot(shown, grammar.aes(x="column_key", y="row_key"))
    plot = plot + grammar.geom_tile(grammar.aes(fill="fill"), color=palette.background, size=1.0)
    for colour, part in shown.groupby("ink"):
        plot = plot + grammar.geom_text(
            grammar.aes(label="text"), data=part, color=colour, size=grammar.text_size(setup.style.label_size)
        )
    plot = plot + grammar.scale_fill_identity()
    plot = plot + grammar.scale_x_discrete(limits=spec.columns, labels=capitalised(spec.columns))
    plot = plot + grammar.scale_y_discrete(limits=spec.rows[::-1], labels=capitalised(spec.rows[::-1]))
    return grammar.finish(plot, setup.style, setup.titles, setup.width, setup.height, legend=False)


def draw_matplotlib(setup: ChartSetup, shown: pd.DataFrame, spec: MatrixSpec) -> Any:
    """Build the significance matrix with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        shown: The tiles with their key columns, fill, text and ink.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from matplotlib.patches import Rectangle

    from pweza.engines import pyplot

    palette = setup.style.palette
    with pyplot.styled_figure(setup.style, setup.width, setup.height, setup.panel) as (figure, axes):
        tiles = zip(shown["column_key"], shown["row_key"], shown["fill"], shown["text"], shown["ink"], strict=True)
        for column, row, fill, text, ink in tiles:
            x, y = spec.columns.index(column), spec.rows.index(row)
            axes.add_patch(
                Rectangle((x - 0.5, y - 0.5), 1, 1, facecolor=fill, edgecolor=palette.background, linewidth=2)
            )
            axes.text(x, y, text, ha="center", va="center", fontsize=setup.style.label_size, color=ink)
        axes.set_xlim(-0.5, len(spec.columns) - 0.5)
        axes.set_ylim(len(spec.rows) - 0.5, -0.5)
        axes.set_xticks(range(len(spec.columns)), capitalised(spec.columns))
        axes.set_yticks(range(len(spec.rows)), capitalised(spec.rows))
        axes.spines[:].set_visible(False)
        axes.tick_params(length=0)
        pyplot.apply_titles(axes, setup.titles, setup.style)
    return figure
