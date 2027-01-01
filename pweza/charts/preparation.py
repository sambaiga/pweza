"""What every chart does before drawing: resolve the style and engine, check the columns, name the axes."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
import math
import warnings

import pandas as pd

from pweza.engines.grammar import Titles
from pweza.errors import MissingColumnError
from pweza.labels import AXIS_SHARE, capital, title_fits
from pweza.palette import Palette
from pweza.settings import resolve
from pweza.sizes import Panel, panel, type_scale
from pweza.style import Style


@dataclass(frozen=True, slots=True)
class ChartSetup:
    """The decisions shared by every chart of one call.

    Attributes:
        style: The style to draw.
        backend: The engine name.
        width: Figure width in inches.
        height: Figure height in inches.
        titles: The figure and axis titles.
        panel: The figure size with the margins that keep the plotting area at its aspect.
    """

    style: Style
    backend: str
    width: float
    height: float
    titles: Titles
    panel: Panel


def column_title(name: str) -> str:
    """A column name as an axis title: underscores become spaces and the first letter is a capital.

    Args:
        name: A column name.

    Returns:
        The title.

    Examples:
        >>> column_title("net_load")
        'Net load'
    """
    return str(capital(name.replace("_", " ")))


def check_columns(frame: pd.DataFrame, columns: dict[str, str | None]) -> None:
    """Check that every named column is in the frame, before anything reads it.

    Args:
        frame: The data.
        columns: Role to column name; roles whose column is ``None`` are optional and skipped.

    Raises:
        MissingColumnError: If a named column is not in the frame; the message lists the columns it has.

    Examples:
        >>> check_columns(pd.DataFrame({"a": [1]}), {"horizontal": "a", "by": None})
    """
    available = tuple(str(name) for name in frame.columns)
    for role, column in columns.items():
        if column is not None and column not in available:
            raise MissingColumnError(role, column, available)


def prepare(
    frame: pd.DataFrame,
    columns: dict[str, str | None],
    *,
    title: str | None,
    xlabel: str | None,
    ylabel: str | None,
    default_horizontal: str,
    default_vertical: str,
    size: str | float,
    backend: str | None,
    style: str | Style | None,
    kind: str = "line",
    aspect: float | None = None,
    legend: bool = False,
    plot_height: float | None = None,
    row_names: Iterable[object] = (),
    subtitle: str | None = None,
    source: str | None = None,
) -> ChartSetup:
    """Check the columns and gather the style, engine, size and titles of a chart.

    Args:
        frame: The data.
        columns: Role to column name; roles whose column is ``None`` are optional and skipped.
        title: The figure title, or ``None`` for none.
        xlabel: The horizontal axis title; ``None`` for the default, ``""`` to hide it.
        ylabel: The vertical axis title; ``None`` for the default, ``""`` to hide it.
        default_horizontal: The default horizontal axis title, before capitalisation of a column name.
        default_vertical: The default vertical axis title.
        size: A named figure size, or a fraction of the text width.
        backend: An engine name, or ``None`` for the current one.
        style: A preset name or ``Style``, or ``None`` for the current one.
        kind: The kind of chart, which picks the default aspect from the style.
        aspect: Width over height of the plotting area; ``None`` for the style's aspect of ``kind``.
        legend: Whether a legend row sits under the axis.
        plot_height: Height of the plotting area in inches, for a chart whose height follows its rows.
        row_names: The names written left of the axis, so that the margin holds the longest.
        subtitle: A line under the title, or ``None`` for none.
        source: The origin of the data, written under the plot, or ``None`` for none.

    Returns:
        The setup.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        UnknownChoiceError: If the size, style or engine is not valid.
        ValueError: If a fraction, the aspect or the plot height is not positive.

    Warns:
        UserWarning: If an axis title is longer than its axis.
    """
    check_columns(frame, columns)
    resolved_style, chosen_backend = resolve(style, backend)
    chosen_style = resolved_style.scaled(type_scale(size) if isinstance(size, str) else 1.0)
    shape = panel(
        size,
        resolved_style,
        aspect=aspect or chosen_style.aspect_of(kind),
        legend=legend,
        title=bool(title),
        plot_height=plot_height,
        row_characters=max((len(str(name)) for name in row_names), default=0),
        subtitle=bool(subtitle),
        source=bool(source),
    )
    width, height = shape.width, shape.height
    titles = Titles(
        title=title,
        horizontal=default_horizontal if xlabel is None else xlabel,
        vertical=default_vertical if ylabel is None else ylabel,
        subtitle=subtitle or None,
        source=source or None,
    )
    points = chosen_style.label_size
    for role, text, length in (
        ("horizontal", titles.horizontal, width * AXIS_SHARE),
        ("vertical", titles.vertical, height * AXIS_SHARE),
    ):
        if text and not title_fits(text, length, points):
            warnings.warn(
                f"the {role} axis title {text!r} is longer than its axis; "
                "name the quantity and define it in the caption",
                UserWarning,
                stacklevel=3,
            )
    return ChartSetup(chosen_style, chosen_backend, width, height, titles, shape)


def first_seen(values: Sequence[object] | pd.Series) -> list[str]:
    """The distinct values in order of first appearance, as text, so legends keep the data's order.

    Args:
        values: A column.

    Returns:
        The distinct values.

    Examples:
        >>> first_seen(["b", "a", "b"])
        ['b', 'a']
    """
    return list(dict.fromkeys(str(value) for value in values))


def capitalised(names: Sequence[str]) -> list[str]:
    """Each name with a leading capital, for legend entries and category ticks.

    Args:
        names: Names such as category values.

    Returns:
        The names as shown.

    Examples:
        >>> capitalised(["observed", "t-SNE"])
        ['Observed', 't-SNE']
    """
    return [str(capital(name)) for name in names]


def group_colours(palette: Palette, count: int, keeps_highlight: bool) -> list[str]:
    """The colour of each group, leaving the highlight colour to the highlighted points when there are any.

    Args:
        palette: The palette of the style.
        count: The number of groups.
        keeps_highlight: Whether a highlight column is drawn, so that no group may use the highlight colour.

    Returns:
        One colour for each group.
    """
    if not keeps_highlight:
        return list(palette.categories(count))
    others = [colour for colour in palette.categories(count + 1) if colour != palette.highlight]
    return others[:count]


LEGEND_CHARACTERS_PER_INCH = 11.0
LEGEND_KEY_CHARACTERS = 6


def legend_rows(names: Sequence[str], width: float) -> int:
    """The number of rows a one-row legend needs to fit in a figure without being clipped.

    An entry takes the characters of its name and about six more for its key; a row holds about eleven characters for
    each inch of figure width.

    Args:
        names: The series names as they are printed in the legend.
        width: Figure width in inches.

    Returns:
        1 when every entry fits in a row, otherwise the smallest number of rows that holds them.
    """
    needed = sum(len(name) + LEGEND_KEY_CHARACTERS for name in names)
    return max(1, math.ceil(needed / (width * LEGEND_CHARACTERS_PER_INCH)))
