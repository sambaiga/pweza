"""The limits and ticks of a value axis: round numbers, about four ticks, nothing clipped. Depends only on numpy."""

from dataclasses import dataclass
from typing import Any

import numpy as np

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
    """

    bottom: float
    top: float
    ticks: tuple[float, ...]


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


def with_ticks(limits: AxisLimits, ticks: Any) -> AxisLimits:
    """The limits with the ticks that were asked for, widened so that every tick lies on the axis.

    Args:
        limits: Limits and ticks chosen from the data.
        ticks: ``None`` to keep the ticks, or the positions wanted.

    Returns:
        The limits unchanged for ``None``; otherwise the same or wider limits and the positions as the ticks.

    Examples:
        >>> with_ticks(AxisLimits(0.0, 60.0, (0.0, 20.0, 40.0, 60.0)), [0, 25, 50, 75])
        AxisLimits(bottom=0.0, top=75.0, ticks=(0.0, 25.0, 50.0, 75.0))
        >>> with_ticks(AxisLimits(0.0, 1.0, (0.0, 1.0)), None)
        AxisLimits(bottom=0.0, top=1.0, ticks=(0.0, 1.0))
    """
    if ticks is None:
        return limits
    positions = tuple(float(tick) for tick in ticks)
    if not positions:
        raise ValueError("yticks needs at least one position")
    return AxisLimits(min(limits.bottom, min(positions)), max(limits.top, max(positions)), positions)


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
