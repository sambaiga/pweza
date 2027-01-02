"""Time axes: the hours of a day, a day of timestamps, and dates by the year, quarter or month."""

from typing import Any

import pandas as pd

from pweza.axes import CALENDAR_STEPS, CALENDAR_TEXT, HOURS_OF_DAY

DAY_HOURS = 24
SIX_HOURS = 6


def hour_axis(axes: Any, *, label: str | None = "Hour of day") -> None:
    """Label a horizontal axis of hours from 0 to 24 as the time of day, every six hours.

    Args:
        axes: The axes.
        label: The axis title; ``None`` leaves it as it is.
    """
    axes.set_xticks(list(HOURS_OF_DAY), [f"{int(hour):02d}" for hour in HOURS_OF_DAY])
    axes.set_xlim(0, DAY_HOURS)
    if label is not None:
        axes.set_xlabel(label)


def time_axis(
    axes: Any, times: pd.Series, step: pd.Timedelta | None = None, *, label: str | None = "Hour of day"
) -> None:
    """Label a horizontal axis of timestamps over one day with the hour, every six hours.

    Args:
        axes: The axes.
        times: The timestamps of the day, without a time zone.
        step: The interval between samples, so that the axis ends one interval after the last; 30 minutes if omitted.
        label: The axis title; ``None`` leaves it as it is.
    """
    import matplotlib.dates as mdates

    axes.set_xlim(times.iloc[0], times.iloc[-1] + (pd.Timedelta(minutes=30) if step is None else step))
    axes.xaxis.set_major_locator(mdates.HourLocator(byhour=range(0, DAY_HOURS, SIX_HOURS)))
    axes.xaxis.set_major_formatter(mdates.DateFormatter("%H"))
    if label is not None:
        axes.set_xlabel(label)


def date_axis(axes: Any, step: str = "years") -> None:
    """Put ticks at the start of each year, quarter or month of a date axis, unrotated.

    Args:
        axes: The axes, with dates on the horizontal axis.
        step: ``"years"``, ``"quarters"`` or ``"months"``.

    Raises:
        ValueError: If ``step`` is not one of those.
    """
    import matplotlib.dates as mdates

    if step not in CALENDAR_STEPS:
        raise ValueError(f"a calendar step is one of {', '.join(CALENDAR_STEPS)}, got {step!r}")
    locators = {
        "years": mdates.YearLocator(),
        "quarters": mdates.MonthLocator((1, 4, 7, 10)),
        "months": mdates.MonthLocator(),
    }
    axes.xaxis.set_major_locator(locators[step])
    axes.xaxis.set_major_formatter(mdates.DateFormatter(CALENDAR_TEXT[CALENDAR_STEPS[step]]))
    axes.tick_params(axis="x", labelrotation=0)
