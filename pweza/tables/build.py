"""Tables from a data frame: ``table`` for any frame and ``metrics`` for a comparison with the best values marked."""

from collections.abc import Sequence

import numpy as np
import pandas as pd

from pweza.labels import capital
from pweza.style import Style
from pweza.tables.theme import GT, cell_style, loc, resolve_style, themed

BEST_TINT = 0.85  # share of white in the fill behind a best value, light enough for readable text


def numeric_columns(frame: pd.DataFrame, skip: str | None) -> tuple[list[str], list[str]]:
    """The float columns and the integer columns of ``frame``, without the stub and without booleans.

    Args:
        frame: The data.
        skip: Column left out, normally the stub.

    Returns:
        The float columns, then the integer columns.
    """
    floats = [column for column in frame.columns if column != skip and pd.api.types.is_float_dtype(frame[column])]
    integers = [
        column
        for column in frame.columns
        if column != skip
        and pd.api.types.is_integer_dtype(frame[column])
        and not pd.api.types.is_bool_dtype(frame[column])
    ]
    return floats, integers


def table(
    frame: pd.DataFrame,
    *,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    stub: str | None = None,
    labels: dict[str, str] | None = None,
    spanners: dict[str, list[str]] | None = None,
    notes: dict[str, str] | None = None,
    percentages: Sequence[str] = (),
    decimals: int = 3,
    interactive: bool = False,
    style: str | Style | None = None,
) -> GT:
    """A table of ``frame`` in the house look.

    Float columns show ``decimals`` places and integer columns carry thousands separators. Text cells and column
    labels start with a capital letter, as in the figures, and missing values are left blank. A footnote attaches
    to the label of the column it qualifies.

    Args:
        frame: The data, one row per table row.
        title: Heading of the table.
        subtitle: Line under the heading.
        source: Source note under the table.
        stub: Column used as row labels.
        labels: Display labels for columns; the others use their name with a capital.
        spanners: Spanner label to the columns it groups.
        notes: Column to the footnote attached to its label.
        percentages: Columns of fractions shown as percentages with one decimal, such as 0.37 as 37.0 %.
        decimals: Decimal places of the other float columns.
        interactive: Sortable and searchable, for long tables on a web page.
        style: A style or preset name; the current style when ``None``.

    Returns:
        The Great Tables object.

    Examples:
        >>> frame = pd.DataFrame({"model": ["lgbm", "ridge"], "mae": [0.8123, 0.9456]})
        >>> "0.812" in table(frame, notes={"mae": "mean absolute error"}).as_raw_html()
        True
    """
    floats, integers = numeric_columns(frame, stub)
    floats = [column for column in floats if column not in percentages]
    shown = frame.copy()
    for column in shown.columns:
        if pd.api.types.is_object_dtype(shown[column]) or pd.api.types.is_string_dtype(shown[column]):
            shown[column] = shown[column].map(capital)
    names = {str(column): str(capital(str(column))) for column in shown.columns if column != stub} | (labels or {})
    result = GT(shown, rowname_col=stub)
    if title or subtitle:
        result = result.tab_header(title=title or "", subtitle=subtitle)
    if floats:
        result = result.fmt_number(columns=floats, decimals=decimals)
    if integers:
        result = result.fmt_integer(columns=integers)
    if percentages:
        result = result.fmt_percent(columns=list(percentages), decimals=1)
    result = result.cols_label(cases=dict(names)).sub_missing(missing_text="")
    for spanner, columns in (spanners or {}).items():
        result = result.tab_spanner(label=spanner, columns=columns)
    if spanners:  # a spanner gathers its columns first; put the others back in the frame's order
        spanned = {column for columns in spanners.values() for column in columns}
        first = min(list(shown.columns).index(column) for column in spanned)
        later = [column for column in list(shown.columns)[first:] if column not in spanned and column != stub]
        if later:
            result = result.cols_move_to_end(columns=later)
    if stub:
        result = result.tab_stubhead(label=names.get(stub, str(capital(stub))))
    for column, note in (notes or {}).items():
        result = result.tab_footnote(footnote=note, locations=loc.column_labels(columns=column))
    if source:
        result = result.tab_source_note(source)
    result = themed(result, style=style)
    return result.opt_interactive(use_search=True, use_sorting=True) if interactive else result


def best_rows(values: pd.Series, lowest: bool) -> list[int]:
    """Positions of the best value of a column, with every tied row; missing values never win.

    Args:
        values: One metric over the rows.
        lowest: Whether a lower value is better.

    Returns:
        The row positions, empty when every value is missing.

    Examples:
        >>> best_rows(pd.Series([0.4, 0.2, 0.2, None]), lowest=True)
        [1, 2]
    """
    numbers = values.to_numpy(dtype=float)
    if np.isnan(numbers).all():
        return []
    best = np.nanmin(numbers) if lowest else np.nanmax(numbers)
    return [int(position) for position in np.flatnonzero(numbers == best)]


def metrics(
    frame: pd.DataFrame,
    *,
    lower_is_better: Sequence[str] = (),
    higher_is_better: Sequence[str] = (),
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    stub: str | None = None,
    labels: dict[str, str] | None = None,
    spanners: dict[str, list[str]] | None = None,
    percentages: Sequence[str] = (),
    decimals: int = 3,
    style: str | Style | None = None,
) -> GT:
    """A comparison of models or runs, with the best value of each metric in bold highlight colour.

    Ties are all marked. A column named in neither list is shown without a mark.

    Args:
        frame: One row per model or run, one column per metric.
        lower_is_better: Metrics where the minimum is best, such as MAE or CRPS.
        higher_is_better: Metrics where the maximum is best, such as coverage skill.
        title: Heading of the table.
        subtitle: Line under the heading.
        source: Source note under the table.
        stub: Column used as row labels, normally the model name.
        labels: Display labels for columns.
        spanners: Spanner label to the columns it groups, such as point and probabilistic scores.
        percentages: Columns of fractions shown as percentages.
        decimals: Decimal places of the other float columns.
        style: A style or preset name; the current style when ``None``.

    Returns:
        The Great Tables object.

    Raises:
        KeyError: If a named metric is not a column of ``frame``.

    Examples:
        >>> runs = pd.DataFrame({"model": ["a", "b"], "MAE": [1.2, 0.9]})
        >>> "0.900" in metrics(runs, lower_is_better=["MAE"], stub="model").as_raw_html()
        True
    """
    missing = [column for column in (*lower_is_better, *higher_is_better) if column not in frame.columns]
    if missing:
        raise KeyError(f"not columns of the frame: {', '.join(map(str, missing))}")
    result = table(
        frame,
        title=title,
        subtitle=subtitle,
        source=source,
        stub=stub,
        labels=labels,
        spanners=spanners,
        percentages=percentages,
        decimals=decimals,
        style=style,
    )
    colours = resolve_style(style).palette
    marks = [(column, True) for column in lower_is_better] + [(column, False) for column in higher_is_better]
    for column, lowest in marks:
        rows = best_rows(frame[column], lowest)
        if rows:
            result = result.tab_style(
                style=[
                    cell_style.fill(color=colours.role_tint("highlight", BEST_TINT)),
                    cell_style.text(weight="bold", color=colours.highlight_dark),
                ],
                locations=loc.body(rows=rows, columns=column),
            )
    return result
