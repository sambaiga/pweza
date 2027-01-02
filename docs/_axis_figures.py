"""The figures of the axes and ticks guide: one line chart for each way of setting an axis, on simulated series."""

import numpy as np
import pandas as pd

import pweza as pw

SEED = 11


def half_hourly_load() -> pd.DataFrame:
    """Simulated load of one feeder over a day at half-hour steps.

    Returns:
        One row per half hour, with ``hour`` from 0.5 to 24 and ``load`` in kW.
    """
    generator = np.random.default_rng(SEED)
    hour = np.linspace(0.5, 24.0, 48)
    load = 38 + 17 * np.sin((hour - 9) / 24 * 2 * np.pi) + generator.normal(0, 1.5, hour.size)
    return pd.DataFrame({"hour": hour, "load": load})


def yearly_counts() -> pd.DataFrame:
    """Simulated number of outages a year, in whole years.

    Returns:
        One row per year from 2015 to 2024, with ``year`` and ``outages``.
    """
    generator = np.random.default_rng(SEED)
    years = np.arange(2015, 2025)
    return pd.DataFrame({"year": years, "outages": 40 - 2 * (years - 2015) + generator.integers(-3, 4, years.size)})


def monthly_sales() -> pd.DataFrame:
    """Simulated sales of a shop over 24 months, in the local currency.

    Returns:
        One row per month from 1 to 24, with ``month`` and ``sales`` between about one and four million.
    """
    generator = np.random.default_rng(SEED)
    month = np.arange(1, 25)
    sales = (
        1_800_000 + 60_000 * month + 500_000 * np.sin(month / 12 * 2 * np.pi) + generator.normal(0, 90_000, month.size)
    )
    return pd.DataFrame({"month": month, "sales": sales})


def daily_demand() -> pd.DataFrame:
    """Simulated daily demand of a feeder over two years.

    Returns:
        One row per day from 2024-01-01 for 730 days, with ``day`` and ``demand`` in kWh.
    """
    generator = np.random.default_rng(SEED)
    day = pd.date_range("2024-01-01", periods=730, freq="D")
    season = 40 + 12 * np.cos((day.day_of_year - 20) / 365.25 * 2 * np.pi)
    return pd.DataFrame({"day": day, "demand": season + generator.normal(0, 2.5, day.size)})


def long_names() -> pd.DataFrame:
    """Simulated monthly sales of fourteen regions with names too long to lie flat on a phone.

    Returns:
        One row per region with ``region`` and ``sales`` in millions.
    """
    generator = np.random.default_rng(SEED)
    regions = ["Dar es Salaam", "Arusha", "Mwanza", "Dodoma", "Mbeya", "Morogoro", "Tanga", "Kilimanjaro"]
    names = [f"{region} region" for region in regions]
    return pd.DataFrame({"region": names, "sales": generator.uniform(1.0, 9.0, len(names))})


def error_by_horizon() -> pd.DataFrame:
    """Simulated forecast error that grows with the horizon, and a rate that falls with it.

    Returns:
        One row per horizon from 1 to 48 hours, with ``horizon``, ``error`` (kW), ``coverage`` (a share) and ``decay``.
    """
    horizon = np.arange(1, 49)
    return pd.DataFrame(
        {
            "horizon": horizon,
            "error": 0.8 + 0.12 * horizon,
            "coverage": 0.93 - 0.003 * horizon,
            "decay": 100 * 0.93**horizon,
        }
    )


def axis_figures() -> dict[str, object]:
    """One figure for each way of setting the ticks and the limits of an axis.

    Returns:
        Figure name to figure.
    """
    load, counts, horizon, sales = half_hourly_load(), yearly_counts(), error_by_horizon(), monthly_sales()
    demand, regions = daily_demand(), long_names()
    common = {"size": "half", "ylabel": "Load (kW)", "xlabel": "Hour"}
    return {
        "axes-default": pw.line(load, "hour", "load", title="Round ticks from the data", **common),
        "axes-hours": pw.line(load, "hour", "load", xticks="hours", title='xticks="hours"', **common),
        "axes-positions": pw.line(
            load, "hour", "load", xticks=range(0, 25, 3), yticks=[20, 40, 60], title="Positions you choose", **common
        ),
        "axes-whole-numbers": pw.line(
            counts, "year", "outages", title="Whole years, no half years", ylabel="Outages", xlabel="Year", size="half"
        ),
        "axes-from-zero": pw.line(
            horizon,
            "horizon",
            "error",
            from_zero=True,
            title="from_zero",
            ylabel="Error (kW)",
            xlabel="Horizon (h)",
            size="half",
        ),
        "axes-unit-interval": pw.line(
            horizon,
            "horizon",
            "coverage",
            unit_interval=True,
            title="unit_interval",
            ylabel="Coverage",
            xlabel="Horizon (h)",
            size="half",
        ),
        "axes-percent": pw.line(
            horizon,
            "horizon",
            "coverage",
            unit_interval=True,
            yformat="percent",
            title='yformat="percent"',
            ylabel="Coverage",
            xlabel="Horizon (h)",
            size="half",
        ),
        "axes-compact": pw.line(
            sales,
            "month",
            "sales",
            yformat="compact",
            title='yformat="compact"',
            ylabel="Sales (TSh)",
            xlabel="Month",
            size="half",
        ),
        "axes-format-string": pw.line(
            load,
            "hour",
            "load",
            xticks="hours",
            xformat="{:.0f} h",
            yformat="{:.0f} kW",
            title="A format string",
            ylabel="",
            xlabel="",
            size="half",
        ),
        "axes-quarters": pw.line(
            demand, "day", "demand", xticks="quarters", title='xticks="quarters"', ylabel="kWh", xlabel="", size="half"
        ),
        "axes-date-text": pw.line(
            demand[demand["day"] < "2025-01-01"],
            "day",
            "demand",
            xticks="quarters",
            xformat="%b",
            title='xformat="%b"',
            ylabel="kWh",
            xlabel="2024",
            size="half",
        ),
        "axes-long-names": pw.bar(
            regions, "region", "sales", size="phone", title="Names turn upright", ylabel="Sales (millions)", xlabel=""
        ),
        "axes-log": pw.line(
            horizon,
            "horizon",
            "decay",
            log=True,
            title="log",
            ylabel="Remaining (%)",
            xlabel="Horizon (h)",
            size="half",
        ),
    }
