"""The figures of the toolkit guide page: hand-made matplotlib figures that use the helpers, on simulated series."""

from typing import Any

import numpy as np
import pandas as pd

from pweza import toolkit

SEED = 20240611


def toolkit_figures() -> dict[str, Any]:
    """Draw the two figures of the page.

    Returns:
        The figures by file name: a panel of one day with every helper, and dates by the quarter.
    """
    generator = np.random.default_rng(SEED)
    hour = np.arange(0, 24.5, 0.5)
    load = 40 + 18 * np.sin((hour - 6) / 24 * 2 * np.pi) + generator.normal(0, 1.5, hour.size)
    days = pd.date_range("2023-01-01", "2024-12-31")
    demand = 40 + 12 * np.cos((days.day_of_year - 20) / 365.25 * 2 * np.pi) + generator.normal(0, 1.0, days.size)
    with toolkit.styled():
        figure, axes = toolkit.new_panel(0.48, 0.62)
        axes.plot(hour, load, label="Load", color="#0369A1", linewidth=1.8)
        axes.plot(hour, load * 0.9, label="Forecast", color="#81B4D0", linestyle="--")
        toolkit.set_value_axis(axes, load)
        toolkit.hour_axis(axes)
        toolkit.tidy(axes)
        toolkit.reference_line(axes, 40, "Mean")
        peak = int(load.argmax())
        toolkit.annotate_extremum(axes, hour[peak], load[peak], "Peak")
        axes.set_ylabel("Load (kW)")
        toolkit.legend_below(axes)
        second, dated = toolkit.new_panel(0.48, 0.62)
        dated.plot(days, demand, color="#0369A1", linewidth=1.2)
        toolkit.set_value_axis(dated, demand)
        toolkit.date_axis(dated, "quarters")
        toolkit.tidy(dated)
        toolkit.fit_ticks(second)
        dated.set_ylabel("Demand (kWh)")
    return {"toolkit-panel": figure, "toolkit-dates": second}
