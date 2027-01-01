"""The figures of the calibration example: the calibration of forecasts of the onset of the rains.

The forecasts and the outcomes are simulated for the documentation.
"""

import numpy as np
import pandas as pd

import pweza as pw

SIZE = "half"


def onset_pit() -> pd.DataFrame:
    """The probability integral transform of three forecasts of the onset of the rains over 300 seasons.

    Returns:
        One row for each season and forecast, with ``pit`` and ``forecast``.
    """
    generator = np.random.default_rng(31)
    count = 300
    draws = {
        "Posterior": generator.random(count),
        "Seasonal outlook": generator.beta(0.4, 0.4, count),
        "Climatology": generator.beta(2.0, 1.3, count),
    }
    return pd.DataFrame(
        [(name, value) for name, values in draws.items() for value in values], columns=["forecast", "pit"]
    )


def interval_coverage() -> pd.DataFrame:
    """The observed coverage of an 80 % interval of the onset, by days ahead, with the seasons behind each point.

    Returns:
        One row for each lead and forecast.
    """
    generator = np.random.default_rng(7)
    leads = np.arange(1, 22, 2)
    counts = generator.integers(60, 140, len(leads))
    rows = [
        (name, lead, float(np.clip(centre - drift * lead / 21 + generator.normal(0, 0.02), 0.3, 1.0)), int(count))
        for name, centre, drift in (("Posterior", 0.81, 0.02), ("Seasonal outlook", 0.74, 0.16))
        for lead, count in zip(leads, counts, strict=True)
    ]
    return pd.DataFrame(rows, columns=["forecast", "lead", "coverage", "seasons"])


def onset_reliability() -> pd.DataFrame:
    """The observed frequency of an onset within a week against the forecast probability, raw and recalibrated.

    Returns:
        One row for each probability level and forecast.
    """
    level = np.linspace(0.1, 0.9, 9)
    return pd.DataFrame(
        [
            (name, value, float(np.clip(0.5 + (value - 0.5) * slope, 0, 1)))
            for name, slope in (("Recalibrated", 0.97), ("Raw", 0.55))
            for value in level
        ],
        columns=["forecast", "level", "observed"],
    )


def calibration_figures() -> dict[str, object]:
    """The figures of the calibration page.

    Returns:
        Figure name to figure.
    """
    pit = onset_pit()
    posterior = pit[pit["forecast"] == "Posterior"]
    return {
        "calibration-pit": pw.pit_ecdf(pit, "pit", by="forecast", size=SIZE),
        "calibration-histogram": pw.histogram(
            posterior, "pit", bins=10, expected="uniform", xlabel="Probability integral transform", size=SIZE
        ),
        "calibration-coverage": pw.coverage(
            interval_coverage(), "lead", "coverage", "seasons", 0.8, by="forecast", xlabel="Days ahead", size=SIZE
        ),
        "calibration-reliability": pw.reliability(
            onset_reliability(), "level", "observed", by="forecast", xlabel="Forecast probability", size=SIZE
        ),
    }
