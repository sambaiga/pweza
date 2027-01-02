"""Reductions of a table of results to the frame a chart draws: extremes, rescaling, correlations, distributions."""

from collections.abc import Sequence
from statistics import NormalDist

import numpy as np
import pandas as pd

MEAN_NAME = "Mean"  # the name of the column that closes a matrix of folds


def extremes(frame: pd.DataFrame, group: str, value: str) -> pd.DataFrame:
    """The best and the worst value of each group, with the most consistent group first.

    A lower value is better. The frame is ready for :func:`pweza.dumbbell` with ``left="best"`` and
    ``right="worst"``.

    Args:
        frame: One row for each observation, such as a day of a method.
        group: Column naming the groups, such as the methods.
        value: Column of the scores; missing values are ignored.

    Returns:
        One row for each group with ``group``, ``best`` (the smallest value) and ``worst`` (the largest), ordered by
        the gap between them, smallest first.

    Raises:
        KeyError: If ``group`` or ``value`` is not a column.

    Examples:
        >>> scores = pd.DataFrame({"method": list("aabb"), "error": [1.0, 5.0, 2.0, 3.0]})
        >>> extremes(scores, "method", "error")
          method  best  worst
        0      b   2.0    3.0
        1      a   1.0    5.0
    """
    table = frame.groupby(group, sort=False)[value].agg(best="min", worst="max")
    ordered = table.loc[(table["worst"] - table["best"]).sort_values(kind="stable").index]
    return ordered.reset_index()


def rescale(frame: pd.DataFrame, within: str, value: str, *, lower_is_better: bool = True) -> pd.Series:
    """Each value rescaled inside its own group so that 0 is the worst and 1 the best.

    Scores of different datasets differ in scale, so each is min-max rescaled among the rows of its dataset. A group
    whose values are all equal, and a missing value, give ``NaN``.

    Args:
        frame: One row for each condition and group.
        within: Column naming the groups inside which to rescale, such as the datasets.
        value: Column of the scores.
        lower_is_better: Whether a lower score is better; ``False`` for a score such as a skill or a width-free
            coverage error that should be large.

    Returns:
        The rescaled values, aligned to the rows of ``frame``.

    Raises:
        KeyError: If ``within`` or ``value`` is not a column.

    Examples:
        >>> scores = pd.DataFrame({"set": list("aaabb"), "error": [1.0, 2.0, 3.0, 5.0, 5.0]})
        >>> rescale(scores, "set", "error").tolist()
        [1.0, 0.5, 0.0, nan, nan]
    """
    grouped = frame.groupby(within, sort=False)[value]
    low, high = grouped.transform("min"), grouped.transform("max")
    span = (high - low).where(high != low)
    scaled = (high - frame[value]) / span if lower_is_better else (frame[value] - low) / span
    return scaled.astype(float)


def with_mean(frame: pd.DataFrame, row: str, column: str, value: str, *, target: float | None = None) -> pd.DataFrame:
    """A matrix of scores in long form with a closing Mean column, the rows ordered by how close they are to a target.

    The rows are the conditions and the columns the folds in the order they first appear. Repeats of one cell are
    averaged. The result feeds :func:`pweza.heatmap`.

    Args:
        frame: One row for each ``row``, ``column`` and repeat.
        row: Column naming the rows, such as the methods.
        column: Column naming the columns, such as the folds.
        value: Column of the scores.
        target: A value the rows should be close to, such as a nominal coverage. The row whose mean is nearest comes
            first. Without a target the rows keep the order of their first appearance.

    Returns:
        One row for each cell, in long form, with the ``Mean`` column last and the rows ordered; the row and column
        names are text.

    Raises:
        KeyError: If a named column is not in the frame.

    Examples:
        >>> scores = pd.DataFrame({"m": list("aabb"), "fold": [1, 2, 1, 2], "cov": [0.8, 0.9, 0.88, 0.92]})
        >>> with_mean(scores, "m", "fold", "cov", target=0.9)["m"].tolist()[:2]
        ['b', 'b']
    """
    cells = frame.assign(**{row: frame[row].astype(str), column: frame[column].astype(str)})
    wide = cells.pivot_table(index=row, columns=column, values=value, sort=False)
    wide = wide.reindex(index=list(dict.fromkeys(cells[row])), columns=list(dict.fromkeys(cells[column])))
    mean = wide.mean(axis=1)
    if target is not None:
        wide = wide.loc[(mean - target).abs().sort_values(kind="stable").index]
        mean = mean.loc[wide.index]
    wide[MEAN_NAME] = mean
    long = wide.rename_axis(columns=column).reset_index().melt(id_vars=row, var_name=column, value_name=value)
    long[row] = pd.Categorical(long[row], categories=list(wide.index), ordered=True)
    long[column] = pd.Categorical(long[column], categories=list(wide.columns), ordered=True)
    ordered = long.sort_values([row, column], kind="stable")
    return ordered.astype({row: str, column: str}).reset_index(drop=True)


def autocorrelation(values: Sequence[float] | pd.Series | np.ndarray, max_lag: int) -> pd.DataFrame:
    """The sample autocorrelation of a series at lags 0 to ``max_lag``, ready for :func:`pweza.acf`.

    The series is centred on its mean and each lag is the sum of products divided by the sum of squares, the usual
    biased estimator, which keeps the values within -1 and 1.

    Args:
        values: The series, at a regular step.
        max_lag: The largest lag, below the length of the series.

    Returns:
        A frame with the columns ``lag`` and ``acf``.

    Raises:
        ValueError: If ``max_lag`` is not between 1 and one less than the length, or the series is constant.

    Examples:
        >>> autocorrelation([1.0, 2.0, 3.0, 4.0], 1)["acf"].round(2).tolist()
        [1.0, 0.25]
    """
    series = np.asarray(values, dtype=float)
    series = series[np.isfinite(series)]
    if not 1 <= max_lag < len(series):
        raise ValueError(f"max_lag must be between 1 and {len(series) - 1}, got {max_lag}")
    centred = series - series.mean()
    total = float(centred @ centred)
    if total == 0.0:
        raise ValueError("the autocorrelation of a constant series is undefined")
    correlation = [float(centred[: len(centred) - lag] @ centred[lag:]) / total for lag in range(max_lag + 1)]
    return pd.DataFrame({"lag": np.arange(max_lag + 1), "acf": correlation})


def rank_by_condition(
    frame: pd.DataFrame, condition: str, item: str, value: str, *, lower_is_better: bool = True
) -> pd.DataFrame:
    """The rank of each item inside each condition, 1 for the best, ready for :func:`pweza.rank_lines`.

    Ties are broken by the order of the rows, so that every rank from 1 to the number of items is used once in each
    condition.

    Args:
        frame: One row for each item and condition.
        condition: Column of the conditions, such as a test window or a backtest.
        item: Column of the items that are ranked, such as models.
        value: Column of the score.
        lower_is_better: Whether a lower score ranks first, as an error does.

    Returns:
        The frame with a ``rank`` column added.

    Raises:
        MissingColumnError: If a named column is not in the frame.

    Examples:
        >>> table = pd.DataFrame({"c": ["a", "a"], "m": ["x", "y"], "s": [2.0, 1.0]})
        >>> rank_by_condition(table, "c", "m", "s")["rank"].tolist()
        [2, 1]
    """
    from pweza.charts.preparation import check_columns

    check_columns(frame, {"condition": condition, "item": item, "value": value})
    ranks = frame.groupby(condition, sort=False)[value].rank(method="first", ascending=lower_is_better)
    return frame.assign(rank=ranks.astype(int))


def correlations(frame: pd.DataFrame, columns: Sequence[str], *, method: str = "pearson") -> pd.DataFrame:
    """The correlation of every pair of columns, one row for each tile of a matrix.

    The frame is ready for :func:`pweza.heatmap` with ``scale="diverging"``, which centres the colours on zero, so a
    positive and a negative correlation of the same size are equally strong.

    Args:
        frame: One row for each observation, such as a day.
        columns: The columns to correlate, in the order of the matrix.
        method: ``"pearson"``, ``"spearman"`` or ``"kendall"``.

    Returns:
        One row for each ordered pair with ``row``, ``column`` and ``correlation``, the diagonal equal to one.

    Raises:
        KeyError: If a column is not in the frame.
        ValueError: If fewer than two columns are given or ``method`` is not one of the three.

    Examples:
        >>> values = pd.DataFrame({"a": [1.0, 2.0, 3.0], "b": [2.0, 4.0, 6.0]})
        >>> correlations(values, ["a", "b"]).round(1)["correlation"].tolist()
        [1.0, 1.0, 1.0, 1.0]
    """
    if len(columns) < 2:
        raise ValueError("a correlation matrix needs at least two columns")
    if method not in {"pearson", "spearman", "kendall"}:
        raise ValueError(f"method must be pearson, spearman or kendall, got {method!r}")
    matrix = frame[list(columns)].corr(method=method)
    names = list(columns)
    return pd.DataFrame(
        {
            "row": np.repeat(names, len(names)),
            "column": np.tile(names, len(names)),
            "correlation": matrix.to_numpy().ravel(),
        }
    )


def cumulative(frame: pd.DataFrame, value: str, *, by: str | None = None, survival: bool = False) -> pd.DataFrame:
    """The empirical distribution of a column: each value with the share of observations at or below it.

    Draw it with ``pw.line(..., step="post")`` for a distribution function, with ``survival=True`` on a logarithmic
    axis for a tail, or with the axes swapped and ``step="pre"`` for a quantile function.

    Args:
        frame: The observations.
        value: The column of values; ``NaN`` is dropped.
        by: Column naming separate samples, each summarised on its own, in order of first appearance.
        survival: Return the share strictly above the value instead, which is 0 at the largest value.

    Returns:
        One row per observation, sorted within each sample, with ``by`` when given, ``value`` and ``probability``.

    Examples:
        >>> sample = pd.DataFrame({"error": [3.0, 1.0, 2.0, 4.0]})
        >>> cumulative(sample, "error")["probability"].tolist()
        [0.25, 0.5, 0.75, 1.0]
        >>> cumulative(sample, "error", survival=True)["probability"].tolist()
        [0.75, 0.5, 0.25, 0.0]
    """
    groups = [(name, part) for name, part in frame.groupby(by, sort=False)] if by else [(None, frame)]
    parts = []
    for name, part in groups:
        ordered = np.sort(part[value].dropna().to_numpy(dtype=float))
        share = np.arange(1, ordered.size + 1) / ordered.size
        result = pd.DataFrame({value: ordered, "probability": 1.0 - share if survival else share})
        parts.append(result.assign(**{by: name}) if by else result)
    combined = pd.concat(parts, ignore_index=True)
    return combined[[by, value, "probability"]] if by else combined


def quantile_pairs(
    frame: pd.DataFrame, value: str, *, by: str | None = None, levels: int | None = None
) -> pd.DataFrame:
    """Each standardised value paired with the quantile of the standard normal distribution at its plotting position.

    The pairs lie on the diagonal when the values are normal. A heavy tail bends the ends away from it, and a skew
    bends one end. Draw them with ``pw.scatter(..., identity=True)``, which draws the diagonal on equal axes.

    Args:
        frame: The observations, such as forecast errors.
        value: The column of values; ``NaN`` is dropped.
        by: Column naming separate samples, each standardised on its own, in order of first appearance.
        levels: The number of evenly spaced quantile levels to compare, which keeps a long sample from overprinting
            itself; every observation is used when omitted.

    Returns:
        One row per observation, or per level, sorted within each sample, with ``by`` when given, ``theoretical`` (the
        normal quantile at the plotting position ``(rank - 0.5) / n``, with ``levels`` in place of ``n`` when given)
        and ``sample`` (the value less its mean, over its sample standard deviation).

    Raises:
        ValueError: If a sample has fewer than three values or no spread.

    Examples:
        >>> errors = pd.DataFrame({"error": [-1.0, 0.0, 1.0]})
        >>> quantile_pairs(errors, "error")["sample"].tolist()
        [-1.0, 0.0, 1.0]
    """
    groups = [(name, part) for name, part in frame.groupby(by, sort=False)] if by else [(None, frame)]
    parts = []
    for name, part in groups:
        ordered = np.sort(part[value].dropna().to_numpy(dtype=float))
        if ordered.size < 3 or ordered.std(ddof=1) == 0:
            raise ValueError(f"a sample needs at least three values and some spread, got {ordered.size} values")
        standard = (ordered - ordered.mean()) / ordered.std(ddof=1)
        count = levels or ordered.size
        plotting = (np.arange(1, count + 1) - 0.5) / count
        normal = NormalDist()
        result = pd.DataFrame(
            {
                "theoretical": [normal.inv_cdf(probability) for probability in plotting],
                "sample": np.quantile(standard, plotting) if levels else standard,
            }
        )
        parts.append(result.assign(**{by: name}) if by else result)
    combined = pd.concat(parts, ignore_index=True)
    return combined[[by, "theoretical", "sample"]] if by else combined


def mean_interval(
    frame: pd.DataFrame,
    groups: str | Sequence[str],
    value: str,
    *,
    level: float = 0.95,
    resamples: int = 2000,
    seed: int = 0,
) -> pd.DataFrame:
    """The mean of each group with a bootstrap interval, ready for :func:`pweza.bar` or :func:`pweza.intervals`.

    Each group's observations are resampled with replacement ``resamples`` times, and the interval is the central
    ``level`` share of the resampled means. It makes no assumption about the shape of the values.

    Args:
        frame: One row for each observation.
        groups: Column or columns naming the groups; the result keeps their order of first appearance.
        value: Column of the values; ``NaN`` is dropped.
        level: Share of the resampled means inside the interval, between 0 and 1.
        resamples: Number of bootstrap resamples of each group, at least 100.
        seed: Seed of the resampling, so that a figure is reproducible.

    Returns:
        One row for each group with the group columns, ``mean``, ``low``, ``high`` and ``count``.

    Raises:
        ValueError: If ``level`` is not between 0 and 1, ``resamples`` is below 100 or a group has no values.

    Examples:
        >>> data = pd.DataFrame({"day": ["Mon", "Mon", "Tue", "Tue"], "peak": [2.0, 2.0, 5.0, 5.0]})
        >>> mean_interval(data, "day", "peak")[["day", "mean", "low", "high"]].values.tolist()
        [['Mon', 2.0, 2.0, 2.0], ['Tue', 5.0, 5.0, 5.0]]
    """
    if not 0 < level < 1:
        raise ValueError(f"level must be between 0 and 1, got {level}")
    if resamples < 100:
        raise ValueError(f"resamples must be at least 100, got {resamples}")
    names = [groups] if isinstance(groups, str) else list(groups)
    generator = np.random.default_rng(seed)
    tail = (1 - level) / 2
    rows = []
    for key, part in frame.groupby(names, sort=False):
        values = part[value].dropna().to_numpy(dtype=float)
        if values.size == 0:
            raise ValueError(f"group {key!r} has no values")
        draws = generator.integers(0, values.size, size=(resamples, values.size))
        means = values[draws].mean(axis=1)
        low, high = np.quantile(means, [tail, 1 - tail])
        labels = key if isinstance(key, tuple) else (key,)
        rows.append((*labels, float(values.mean()), float(low), float(high), int(values.size)))
    return pd.DataFrame(rows, columns=[*names, "mean", "low", "high", "count"])


def letter_values(frame: pd.DataFrame, group: str, value: str, *, levels: int | None = None) -> pd.DataFrame:
    """The letter values of each group: nested intervals that halve the tail at each level.

    Level 1 is the box of the quartiles, holding half the values. Level 2 holds three quarters, between the eighths,
    level 3 seven eighths, and so on, so that a large sample shows its tails as well as its centre. Each level needs
    enough values to be estimated, so the number of levels defaults to ``floor(log2(n)) - 3``, at least 1
    (Hofmann, Wickham and Kafadar, 2017, "Letter-value plots: boxplots for large data").

    Args:
        frame: One row for each observation.
        group: Column naming the groups; the result keeps their order of first appearance.
        value: Column of the values; ``NaN`` is dropped.
        levels: The number of levels for every group, at least 1; derived from the size of each group when omitted.

    Returns:
        One row for each group and level with ``group``, ``level``, ``low``, ``high``, ``median`` and ``count``.

    Raises:
        ValueError: If ``levels`` is below 1 or a group has no values.

    Examples:
        >>> data = pd.DataFrame({"day": "Mon", "peak": range(1, 101)})
        >>> letter_values(data, "day", "peak", levels=2)[["level", "low", "high"]].round(1).values.tolist()
        [[1.0, 25.8, 75.2], [2.0, 13.4, 87.6]]
    """
    if levels is not None and levels < 1:
        raise ValueError(f"levels must be at least 1, got {levels}")
    rows = []
    for key, part in frame.groupby(group, sort=False):
        values = np.sort(part[value].dropna().to_numpy(dtype=float))
        if values.size == 0:
            raise ValueError(f"group {key!r} has no values")
        depth = levels or max(1, int(np.floor(np.log2(values.size))) - 3)
        tails = 0.5 ** (np.arange(1, depth + 1) + 1)
        low, high = np.quantile(values, tails), np.quantile(values, 1 - tails)
        median = float(np.median(values))
        rows.extend(
            (key, level + 1, float(a), float(b), median, int(values.size))
            for level, (a, b) in enumerate(zip(low, high, strict=True))
        )
    return pd.DataFrame(rows, columns=[group, "level", "low", "high", "median", "count"])
