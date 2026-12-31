"""What every chart does before drawing: resolve the style and engine, check the columns, name the axes."""

from collections.abc import Sequence
from dataclasses import dataclass

import pandas as pd

from pweza.engines.grammar import Titles
from pweza.errors import MissingColumnError
from pweza.labels import capital
from pweza.settings import resolve
from pweza.sizes import figure_size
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
    """

    style: Style
    backend: str
    width: float
    height: float
    titles: Titles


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


def prepare(
    frame: pd.DataFrame,
    columns: dict[str, str | None],
    *,
    title: str | None,
    xlabel: str | None,
    ylabel: str | None,
    default_horizontal: str,
    default_vertical: str,
    size: str,
    backend: str | None,
    style: str | Style | None,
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
        size: A named figure size.
        backend: An engine name, or ``None`` for the current one.
        style: A preset name or ``Style``, or ``None`` for the current one.

    Returns:
        The setup.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        UnknownChoiceError: If the size, style or engine is not valid.
    """
    available = tuple(str(name) for name in frame.columns)
    for role, column in columns.items():
        if column is not None and column not in available:
            raise MissingColumnError(role, column, available)
    chosen_style, chosen_backend = resolve(style, backend)
    width, height = figure_size(size)
    titles = Titles(
        title=title,
        horizontal=default_horizontal if xlabel is None else xlabel,
        vertical=default_vertical if ylabel is None else ylabel,
    )
    return ChartSetup(chosen_style, chosen_backend, width, height, titles)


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
