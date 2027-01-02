"""Figures of the categorical data page: the daily peak load of a feeder by day of the week and season, simulated."""

import numpy as np
import pandas as pd

import pweza as pw
from pweza.summaries import mean_interval

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
LIMIT_KW = 8.0
WEEKS = 20


def daily_peaks() -> pd.DataFrame:
    """The simulated daily peak load of one feeder, for twenty weeks of each of two seasons.

    Weekdays peak near 7 kW and Sundays near 5 kW; the wet season adds about 1 kW and spreads the values more.

    Returns:
        One row for each day, with ``day``, ``season`` and ``peak`` in kW.
    """
    generator = np.random.default_rng(31)
    level = {"Mon": 6.6, "Tue": 6.9, "Wed": 7.0, "Thu": 7.1, "Fri": 7.3, "Sat": 5.8, "Sun": 5.0}
    rows = []
    for season, shift, spread in (("Dry", 0.0, 0.6), ("Wet", 1.0, 0.9)):
        for day in DAYS:
            peaks = generator.normal(level[day] + shift, spread, WEEKS)
            rows.extend((day, season, float(peak)) for peak in peaks)
    return pd.DataFrame(rows, columns=["day", "season", "peak"])


def half_hourly_load() -> pd.DataFrame:
    """The simulated half-hourly load of one feeder, 20 weeks of readings for each day of the week.

    The load is skewed to the right, as a load is, and higher on Thursday and Friday than on the weekend.

    Returns:
        One row for each reading, with ``day`` and ``load`` in kW; 960 readings for each day.
    """
    generator = np.random.default_rng(37)
    scale = {"Mon": 1.0, "Tue": 1.0, "Wed": 1.0, "Thu": 1.1, "Fri": 1.2, "Sat": 0.8, "Sun": 0.7}
    rows = [(day, float(load)) for day in DAYS for load in generator.gamma(3.0, 0.5 * scale[day], 48 * 7 * WEEKS // 7)]
    return pd.DataFrame(rows, columns=["day", "load"])


def days_above_limit(peaks: pd.DataFrame) -> pd.DataFrame:
    """The number of days on which the peak passed the limit, for each day of the week.

    Args:
        peaks: The frame of :func:`daily_peaks`.

    Returns:
        One row for each day of the week, with ``day`` and ``days``.
    """
    over = peaks[peaks["peak"] > LIMIT_KW]
    counts = over.groupby("day").size().reindex(DAYS, fill_value=0)
    return pd.DataFrame({"day": DAYS, "days": counts.to_numpy()})


def categorical_figures() -> dict[str, object]:
    """The seven figures of the categorical data page.

    Returns:
        Figure name to figure.
    """
    peaks = daily_peaks()
    dry = peaks[peaks["season"] == "Dry"]
    means = mean_interval(peaks, ["day", "season"], "peak")
    counts = days_above_limit(peaks)
    return {
        "categorical-strip": pw.strip(
            dry, "day", "peak", reference=LIMIT_KW, xlabel="Day of the week", ylabel="Daily peak (kW)", size="half"
        ),
        "categorical-swarm": pw.strip(
            peaks[peaks["season"] == "Wet"],
            "day",
            "peak",
            swarm=True,
            reference=LIMIT_KW,
            xlabel="Day of the week",
            ylabel="Daily peak (kW)",
            size="two_thirds",
        ),
        "categorical-letters": pw.strip(
            half_hourly_load(),
            "day",
            "load",
            boxes="letters",
            points=False,
            xlabel="Day of the week",
            ylabel="Half-hourly load (kW)",
            size="two_thirds",
        ),
        "categorical-dodged": pw.strip(
            peaks,
            "day",
            "peak",
            by="season",
            boxes=True,
            reference=LIMIT_KW,
            xlabel="Day of the week",
            ylabel="Daily peak (kW)",
            size="two_thirds",
        ),
        "categorical-means": pw.bar(
            means,
            "day",
            "mean",
            by="season",
            lower="low",
            upper="high",
            reference=LIMIT_KW,
            xlabel="Day of the week",
            ylabel="Mean daily peak (kW)",
            size="two_thirds",
        ),
        "categorical-points": pw.line(
            means,
            "day",
            "mean",
            by="season",
            lower="low",
            upper="high",
            markers=True,
            uniform=True,
            ylabel="Mean daily peak (kW)",
            xlabel="Day of the week",
            size="two_thirds",
        ),
        "categorical-counts": pw.bar(
            counts, "day", "days", xlabel="Day of the week", ylabel="Days above the limit", size="half"
        ),
    }
