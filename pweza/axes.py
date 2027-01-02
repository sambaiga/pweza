"""The limits and ticks of a value axis: round numbers, about four ticks, nothing clipped. Depends only on numpy."""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

NICE_STEPS = (1.0, 2.0, 2.5, 5.0, 10.0)  # multiples of a power of ten that a tick step may take
PADDING = 0.04  # share of the data range left above and below the data
TICK_INTERVALS = 4  # about this many tick intervals on an axis
INTEGER_TICK_INTERVALS = 8  # the most intervals on an axis of whole numbers


@dataclass(frozen=True, slots=True)
class AxisLimits:
    """Where a value axis starts and ends, and where its ticks are.

    Attributes:
        bottom: Lower limit.
        top: Upper limit.
        ticks: Tick positions, at multiples of one round step inside the limits.
        labels: The text of each tick when a format was asked for; empty for the engine's own text.
    """

    bottom: float
    top: float
    ticks: tuple[float, ...]
    labels: tuple[str, ...] = ()


def round_step(span: float, intervals: int = TICK_INTERVALS) -> float:
    """The smallest round tick step (1, 2, 2.5, 5 or 10 times a power of ten) that gives at most ``intervals``.

    Args:
        span: Range the ticks must cover, positive.
        intervals: The number of tick intervals wanted.

    Returns:
        The step.

    Raises:
        ValueError: If ``span`` or ``intervals`` is not positive.

    Examples:
        >>> round_step(61.4), round_step(1.0), round_step(0.07)
        (20.0, 0.25, 0.02)
    """
    if span <= 0 or intervals <= 0:
        raise ValueError(f"span and intervals must be positive, got {span} and {intervals}")
    raw = span / intervals
    magnitude = 10.0 ** np.floor(np.log10(raw))
    for factor in NICE_STEPS:
        if factor * magnitude >= raw * (1 - 1e-9):
            return float(factor * magnitude)
    return float(10.0 * magnitude)  # pragma: no cover - the last factor is 10, which always passes


def padded_limits(*values: Any, share: float = PADDING, minimum: float = 1e-9) -> tuple[float, float] | None:
    """The smallest and largest value of every array, each side widened by a share of their range.

    A small margin keeps a marker at an extreme off the axis line. Pass every array the axis will show, so that all of
    them set the margin.

    Args:
        *values: The arrays the axis will show; empty ones are skipped.
        share: Margin as a share of the range, or of the magnitude (or of one) for a constant.
        minimum: The smallest margin.

    Returns:
        ``(lower, upper)``, or ``None`` when there is nothing to show or a value is not finite, so that the caller
        keeps the engine's own limits.

    Examples:
        >>> padded_limits([0.0, 10.0], share=0.1)
        (-1.0, 11.0)
        >>> padded_limits([]), padded_limits([1.0, float("nan")])
        (None, None)
    """
    arrays = [np.asarray(array, dtype=float).ravel() for array in values if np.size(array)]
    if not arrays:
        return None
    together = np.concatenate(arrays)
    if not np.all(np.isfinite(together)):
        return None
    lower, upper = float(together.min()), float(together.max())
    margin = share * (upper - lower) if upper > lower else max(abs(upper), 1.0) * share
    margin = max(margin, minimum)
    return lower - margin, upper + margin


def nice_limits(
    *values: np.ndarray | list[float],
    padding: float = PADDING,
    intervals: int = TICK_INTERVALS,
    from_zero: bool = False,
    unit_interval: bool = False,
    floor: float | None = None,
    cap: float | None = None,
) -> AxisLimits:
    """Limits and ticks for the data of an axis, by rule.

    With ``low`` and ``high`` the data's extremes, each widened by ``padding`` of the range, the tick step is a round
    step giving about four intervals; the top is ``high`` rounded up to the step and the bottom ``low`` rounded
    down to half the step. Ticks are the multiples of the step inside the axis. A rate bounded by 0 and 1 gets
    ``unit_interval``, a non-negative quantity such as an error or a width gets ``from_zero``.

    Args:
        *values: The arrays or lists the axis shows; ``NaN`` is ignored.
        padding: Share of the data range left outside the data.
        intervals: The number of tick intervals wanted.
        from_zero: Start the axis at 0, for a quantity whose natural floor is zero.
        unit_interval: Fix the axis to 0 to 1 with ticks at the quarters, for a rate.
        floor: Lowest allowed limit.
        cap: Highest allowed limit.

    Returns:
        The limits and the ticks.

    Raises:
        ValueError: If there is no finite value to fit.

    Examples:
        >>> limits = nice_limits([14.6, 71.4])
        >>> limits.bottom, limits.top, limits.ticks
        (10.0, 80.0, (20.0, 40.0, 60.0, 80.0))
        >>> nice_limits([0.2, 0.9], unit_interval=True).ticks
        (0.0, 0.25, 0.5, 0.75, 1.0)
    """
    if unit_interval:
        return AxisLimits(0.0, 1.0, (0.0, 0.25, 0.5, 0.75, 1.0))
    data = np.concatenate([np.asarray(part, dtype=float).ravel() for part in values]) if values else np.array([])
    data = data[np.isfinite(data)]
    if from_zero:
        data = np.append(data, 0.0)
        floor = 0.0 if floor is None else max(floor, 0.0)
    if data.size == 0:
        raise ValueError("an axis needs at least one finite value to fit")
    low, high = float(data.min()), float(data.max())
    margin = (high - low) * padding if high > low else max(abs(high), 1.0) * padding
    low, high = low - margin, high + margin
    step = round_step(high - low, intervals)
    bottom = float(np.floor(low / (step / 2)) * (step / 2))
    top = float(np.ceil(high / step) * step)
    if floor is not None:
        bottom = max(bottom, floor)
    if cap is not None:
        top = min(top, cap)
    first = np.ceil(bottom / step - 1e-9) * step
    ticks = tuple(round(float(tick), 10) + 0.0 for tick in np.arange(first, top + step / 2, step))
    return AxisLimits(round(bottom, 10) + 0.0, round(top, 10) + 0.0, ticks)


def log_limits(*values: np.ndarray | list[float]) -> AxisLimits:
    """Limits and ticks for a logarithmic axis: whole powers of ten that contain the data.

    Args:
        *values: The arrays or lists the axis shows; ``NaN`` is ignored.

    Returns:
        The limits, the power of ten at or below the smallest value and the power at or above the largest, and a
        tick at every power of ten between them.

    Raises:
        ValueError: If there is no finite value, or a value is not above zero.

    Examples:
        >>> limits = log_limits([0.004, 0.6])
        >>> limits.bottom, limits.top, limits.ticks
        (0.001, 1.0, (0.001, 0.01, 0.1, 1.0))
    """
    data = np.concatenate([np.asarray(part, dtype=float).ravel() for part in values]) if values else np.array([])
    data = data[np.isfinite(data)]
    if data.size == 0:
        raise ValueError("an axis needs at least one finite value to fit")
    if (data <= 0).any():
        raise ValueError("a logarithmic axis needs values above zero")
    low = int(np.floor(np.log10(data.min()) + 1e-12))
    high = int(np.ceil(np.log10(data.max()) - 1e-12))
    if high == low:
        high += 1
    ticks = tuple(float(10.0**power) for power in range(low, high + 1))
    return AxisLimits(ticks[0], ticks[-1], ticks)


def shared_limits(
    *values: np.ndarray | list[float], from_zero: bool = False, unit_interval: bool = False
) -> AxisLimits:
    """One set of limits and ticks for several figures, so that their axes can be compared by eye.

    Give the values of every figure that will share the axis; pass the result as ``limits`` to each chart.

    Args:
        *values: The columns or arrays of all the figures; ``NaN`` is ignored.
        from_zero: Start the axis at 0, for an error or a width.
        unit_interval: Fix the axis to 0 to 1, for a rate.

    Returns:
        The limits and ticks that hold every value.

    Raises:
        ValueError: If there is no finite value to fit.

    Examples:
        >>> shared_limits([1.0, 3.0], [2.0, 9.0]).top
        10.0
    """
    return nice_limits(*values, from_zero=from_zero, unit_interval=unit_interval)


def integer_ticks(low: float, high: float, intervals: int = INTEGER_TICK_INTERVALS) -> tuple[float, ...]:
    """Whole-number ticks for an axis of counts, slots or years, never a half.

    The step is the smallest of 1, 2, 5, 10, 20, 50, and so on that gives at most ``intervals`` intervals.

    Args:
        low: The smallest value shown.
        high: The largest value shown.
        intervals: The most tick intervals wanted.

    Returns:
        The multiples of the step from ``low`` to ``high``, inclusive.

    Raises:
        ValueError: If ``high`` is below ``low`` or ``intervals`` is not positive.

    Examples:
        >>> integer_ticks(1, 9)
        (1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0)
        >>> integer_ticks(0, 100)
        (0.0, 20.0, 40.0, 60.0, 80.0, 100.0)
    """
    if high < low or intervals <= 0:
        raise ValueError(f"need low <= high and a positive number of intervals, got {low}, {high}, {intervals}")
    span = high - low
    step = next(
        factor * 10.0**power
        for power in range(0, 15)
        for factor in (1.0, 2.0, 5.0)
        if span / (factor * 10.0**power) <= intervals
    )
    first = np.ceil(low / step - 1e-9) * step
    return tuple(float(tick) + 0.0 for tick in np.arange(first, high + step / 2, step))


def tick_text(ticks: Any) -> list[str]:
    """The text of the ticks of an axis, without a thousands separator, so that a year reads 2024 and not 2,024.

    Args:
        ticks: The tick positions.

    Returns:
        One text for each tick: a whole number without decimals, any other number in its shortest form.

    Examples:
        >>> tick_text([2023, 2024.0, 0.25])
        ['2023', '2024', '0.25']
    """
    return [f"{int(tick)}" if float(tick).is_integer() else f"{float(tick):g}" for tick in ticks]


def horizontal_ticks(values: Any) -> tuple[float, ...]:
    """The ticks of a numeric horizontal axis: whole numbers for whole-number data, else round steps inside the data.

    Args:
        values: The column the axis shows, numeric.

    Returns:
        The tick positions.

    Examples:
        >>> horizontal_ticks(np.arange(1, 10))[:3]
        (1.0, 2.0, 3.0)
        >>> horizontal_ticks(np.array([0.5, 1.0, 2.5]))
        (1.0, 2.0)
    """
    data = np.asarray(values, dtype=float)
    data = data[np.isfinite(data)]
    low, high = float(data.min()), float(data.max())
    if np.all(data == np.round(data)):
        return integer_ticks(low, high)
    return tuple(tick for tick in nice_limits([low, high]).ticks if low <= tick <= high)


HOURS_OF_DAY = (0.0, 6.0, 12.0, 18.0, 24.0)  # the ticks of an axis that shows one day


FORMAT_NAMES = ("percent", "thousands", "compact")
COMPACT_UNITS = ((1e9, "B"), (1e6, "M"), (1e3, "k"))
MOST_DECIMALS = 3
COMPACT_DECIMALS = 2  # before the letter of a compact number, trailing zeros dropped


def shortest(value: float, decimals: int) -> str:
    """A number with as few decimals as show it, at most ``decimals``.

    Args:
        value: The number.
        decimals: The most decimals to write.

    Returns:
        The text, for example ``"12.5"`` or ``"12"``.

    Examples:
        >>> shortest(12.5, 3), shortest(12.0, 3), shortest(1 / 3, 2)
        ('12.5', '12', '0.33')
    """
    return f"{value:.{decimals}f}".rstrip("0").rstrip(".") if decimals else f"{value:.0f}"


def decimals_needed(values: list[float]) -> int:
    """The fewest decimals, up to three, at which every value is shown exactly.

    Args:
        values: The numbers to show.

    Returns:
        A count of decimals from 0 to 3.

    Examples:
        >>> decimals_needed([0.0, 25.0, 50.0]), decimals_needed([12.5, 25.0])
        (0, 1)
    """
    for decimals in range(MOST_DECIMALS + 1):
        if all(abs(value - round(value, decimals)) < 1e-9 * max(1.0, abs(value)) for value in values):
            return decimals
    return MOST_DECIMALS


def compact_text(value: float, decimals: int) -> str:
    """A number with a unit letter for thousands, millions and billions, such as 1.2k or 3M.

    Args:
        value: The number.
        decimals: The most decimals before the letter.

    Returns:
        The text.

    Examples:
        >>> compact_text(1200.0, 2), compact_text(3_000_000.0, 2), compact_text(250.0, 2), compact_text(0.0, 2)
        ('1.2k', '3M', '250', '0')
    """
    for size, letter in COMPACT_UNITS:
        if abs(value) >= size:
            return shortest(value / size, decimals) + letter
    return shortest(value, decimals)


def format_ticks(ticks: Any, how: str | None) -> tuple[str, ...]:
    """The text of the ticks of an axis in a named format or by a format string.

    ``"percent"`` reads the values as shares, so 0.25 is written 25 %. ``"thousands"`` writes a separator between
    thousands, ``"compact"`` a letter for thousands, millions and billions. Any other text is a format string for one
    value, such as ``"{:,.0f} TSh"`` or ``"{:.1f} kW"``.

    Args:
        ticks: The tick positions.
        how: ``None`` for the plain text of :func:`tick_text`, a name, or a format string.

    Returns:
        One text for each tick.

    Raises:
        ValueError: If ``how`` is neither a name nor a format string with a replacement field.

    Examples:
        >>> format_ticks([0, 0.25, 0.5], "percent")
        ('0 %', '25 %', '50 %')
        >>> format_ticks([0, 1500, 3_000_000], "compact")
        ('0', '1.5k', '3M')
        >>> format_ticks([0, 2500], "thousands"), format_ticks([5, 10], "{:.1f} kW")
        (('0', '2,500'), ('5.0 kW', '10.0 kW'))
    """
    values = [float(tick) for tick in ticks]
    if how is None:
        return tuple(tick_text(values))
    if how == "percent":
        decimals = decimals_needed([value * 100 for value in values])
        return tuple(f"{shortest(value * 100, decimals)} %" for value in values)
    if how == "thousands":
        decimals = decimals_needed(values)
        return tuple(f"{value:,.{decimals}f}" for value in values)
    if how == "compact":
        return tuple(compact_text(value, COMPACT_DECIMALS) for value in values)
    if "{" not in how:
        raise ValueError(
            f"a format is one of {', '.join(FORMAT_NAMES)} or a format string such as '{{:.1f}} kW', got {how!r}"
        )
    return tuple(how.format(value) for value in values)


def with_format(limits: AxisLimits, how: str | None) -> AxisLimits:
    """The limits with the text of their ticks in a format.

    Args:
        limits: Limits and ticks.
        how: A name or format string for :func:`format_ticks`, or ``None`` to leave the text to the engine.

    Returns:
        The limits unchanged for ``None``; otherwise the same limits with the formatted text.

    Examples:
        >>> with_format(AxisLimits(0.0, 1.0, (0.0, 0.5, 1.0)), "percent").labels
        ('0 %', '50 %', '100 %')
    """
    if how is None:
        return limits
    return AxisLimits(limits.bottom, limits.top, limits.ticks, format_ticks(limits.ticks, how))


def with_ticks(limits: AxisLimits, ticks: Any) -> AxisLimits:
    """The limits with the ticks that were asked for, widened so that every tick lies on the axis.

    Args:
        limits: Limits and ticks chosen from the data.
        ticks: ``None`` to keep the ticks, or the positions wanted.

    Returns:
        The limits unchanged for ``None``; otherwise the same or wider limits and the positions as the ticks.

    Examples:
        >>> with_ticks(AxisLimits(0.0, 60.0, (0.0, 20.0, 40.0, 60.0)), [0, 25, 50, 75])
        AxisLimits(bottom=0.0, top=75.0, ticks=(0.0, 25.0, 50.0, 75.0), labels=())
        >>> with_ticks(AxisLimits(0.0, 1.0, (0.0, 1.0)), None)
        AxisLimits(bottom=0.0, top=1.0, ticks=(0.0, 1.0), labels=())
    """
    if ticks is None:
        return limits
    positions = tuple(float(tick) for tick in ticks)
    if not positions:
        raise ValueError("yticks needs at least one position")
    return AxisLimits(min(limits.bottom, min(positions)), max(limits.top, max(positions)), positions)


CALENDAR_STEPS = {"months": "MS", "quarters": "QS", "years": "YS"}
CALENDAR_TEXT = {"MS": "%b %Y", "QS": "%b %Y", "YS": "%Y"}


def calendar_step(first: pd.Timestamp, last: pd.Timestamp) -> str:
    """The calendar step whose ticks are neither crowded nor sparse over a span of dates.

    Args:
        first: The earliest date.
        last: The latest date.

    Returns:
        ``"years"`` over 18 months or more, ``"quarters"`` over six months or more, else ``"months"``; at most about
        six ticks, so that the text fits a phone.

    Examples:
        >>> calendar_step(pd.Timestamp("2020-01-01"), pd.Timestamp("2025-01-01"))
        'years'
        >>> calendar_step(pd.Timestamp("2024-01-01"), pd.Timestamp("2025-01-01"))
        'quarters'
    """
    days = (last - first).days
    return "years" if days >= 548 else "quarters" if days >= 183 else "months"


def calendar_ticks(
    column: pd.Series, step: str | None, how: str | None = None
) -> tuple[tuple[Any, ...], tuple[str, ...]]:
    """Ticks at the start of every month, quarter or year of a column of dates, with their text.

    Args:
        column: The dates.
        step: ``"months"``, ``"quarters"``, ``"years"``, or ``None`` to choose from the span of the dates.
        how: ``None`` for the usual text (``Jan 2024``, ``2024`` for years), or a ``strftime`` format such as ``"%b"``.

    Returns:
        The tick dates inside the span and their text.

    Raises:
        ValueError: If ``step`` is not a calendar step, or the column has no dates.

    Examples:
        >>> dates = pd.Series(pd.date_range("2024-01-01", "2024-12-31"))
        >>> calendar_ticks(dates, "quarters")[1]
        ('Jan 2024', 'Apr 2024', 'Jul 2024', 'Oct 2024')
    """
    if step is not None and step not in CALENDAR_STEPS:
        raise ValueError(f"a calendar step is one of {', '.join(CALENDAR_STEPS)}, got {step!r}")
    dates = pd.to_datetime(column).dropna()
    if dates.empty:
        raise ValueError("calendar ticks need at least one date")
    frequency = CALENDAR_STEPS[step or calendar_step(dates.min(), dates.max())]
    stamps = pd.date_range(dates.min().normalize(), dates.max(), freq=frequency)
    text = how if how and "%" in how else CALENDAR_TEXT[frequency]
    return tuple(stamps.to_pydatetime()), tuple(stamp.strftime(text) for stamp in stamps)


def resolve_ticks(ticks: Any) -> tuple[float, ...] | None:
    """The tick positions a chart was asked for: a sequence as it is, ``"hours"`` for the ticks of one day.

    Args:
        ticks: ``None`` to leave the choice to the chart, ``"hours"``, or the positions.

    Returns:
        The positions, or ``None`` when none were asked for.

    Raises:
        ValueError: If ``ticks`` is a string other than ``"hours"``.

    Examples:
        >>> resolve_ticks("hours")
        (0.0, 6.0, 12.0, 18.0, 24.0)
        >>> resolve_ticks(range(0, 3)), resolve_ticks(None)
        ((0.0, 1.0, 2.0), None)
    """
    if ticks is None:
        return None
    if isinstance(ticks, str):
        if ticks != "hours":
            raise ValueError(f"ticks may be 'hours' or a sequence of positions, got {ticks!r}")
        return HOURS_OF_DAY
    return tuple(float(tick) for tick in ticks)
