"""The figures of the case examples: grouping and anomalies, the end of life of a battery, a planting date.

Every data set is simulated for the documentation, with the shape of the real case it stands for.
"""

import numpy as np
import pandas as pd

import pweza as pw

SIZE = "half"


def group_selection() -> pd.DataFrame:
    """The silhouette index of a clustering of daily load profiles for two to ten groups.

    Returns:
        One row for each number of groups, with ``groups`` and ``silhouette``.
    """
    groups = np.arange(2, 11)
    silhouette = 0.24 + 0.2 * np.exp(-((groups - 4) ** 2) / 3.0) - 0.012 * (groups - 4) ** 2 * (groups > 4)
    return pd.DataFrame({"groups": groups, "silhouette": silhouette})


def household_p_values() -> pd.DataFrame:
    """The p-value of the daily peak of 400 households against their group, most of them typical.

    Returns:
        One row for each household, with ``p_value``.
    """
    generator = np.random.default_rng(21)
    typical = generator.uniform(0, 1, 360)
    unusual = generator.beta(0.3, 40, 40)
    return pd.DataFrame({"p_value": np.concatenate([typical, unusual])})


def flagged_households(p_values: pd.Series, level: float = 0.05) -> pd.DataFrame:
    """The households flagged by an uncorrected threshold and by the Benjamini-Hochberg rule.

    Args:
        p_values: One p-value for each household.
        level: The threshold of the test and the false discovery rate.

    Returns:
        One row for each rule, with ``rule`` and ``flagged``.
    """
    ordered = np.sort(p_values.to_numpy())
    limits = level * np.arange(1, len(ordered) + 1) / len(ordered)
    passing = np.flatnonzero(ordered <= limits)
    corrected = int(passing.max() + 1) if passing.size else 0
    return pd.DataFrame(
        {"rule": ["Uncorrected", "Benjamini-Hochberg"], "flagged": [int((ordered < level).sum()), corrected]}
    )


def detection_curves() -> pd.DataFrame:
    """The share of injected anomalies that three detectors find, by the size of the anomaly.

    Returns:
        One row for each size and detector.
    """
    size = np.linspace(0, 60, 13)
    midpoints = {"Distance": 24.0, "Forest": 30.0, "Threshold": 40.0}
    rows = [
        (name, value, 1 / (1 + np.exp(-(value - centre) / 6.0))) for name, centre in midpoints.items() for value in size
    ]
    return pd.DataFrame(rows, columns=["detector", "size", "detected"])


def survival_curves() -> pd.DataFrame:
    """The chance that a battery holds 80 % of its capacity, against the cycles, with a 90 % band.

    Returns:
        One row for each cycle, with the median, the band and a second line for the warranty model.
    """
    cycles = np.linspace(0, 3000, 61)
    median = 1 / (1 + (cycles / 1900) ** 5.5)
    spread = 0.14 * np.sin(np.pi * np.clip(median, 0, 1))
    rows = [
        ("Posterior", c, m, max(m - s, 0.0), min(m + s, 1.0)) for c, m, s in zip(cycles, median, spread, strict=True)
    ]
    rows += [("Warranty model", c, 1 / (1 + (c / 1500) ** 7), np.nan, np.nan) for c in cycles]
    return pd.DataFrame(rows, columns=["curve", "cycles", "survival", "lower", "upper"])


def replacement_value() -> pd.DataFrame:
    """The relative value of three replacement rules against the cost-loss ratio of the operator.

    Returns:
        One row for each ratio and rule.
    """
    ratios = np.logspace(-2, 0, 40)
    peaks = {"Fixed interval": (0.12, 0.6, 0.5), "Wear model": (0.25, 0.05, 0.45), "Bayesian": (0.5, 0.3, 0.5)}
    rows = [
        (rule, ratio, peak * np.exp(-((np.log10(ratio / centre)) ** 2) / (2 * width**2)) - 0.03)
        for rule, (peak, centre, width) in peaks.items()
        for ratio in ratios
    ]
    return pd.DataFrame(rows, columns=["rule", "ratio", "value"])


def quoted_life() -> pd.DataFrame:
    """The life quoted for one battery, in cycles, under three priors, with a 90 % interval.

    Returns:
        One row for each prior.
    """
    return pd.DataFrame(
        {
            "prior": ["Flat", "Weak", "Fleet"],
            "life": [1750.0, 1880.0, 1930.0],
            "low": [1180.0, 1520.0, 1700.0],
            "high": [2620.0, 2350.0, 2190.0],
        }
    )


def onset_days() -> pd.DataFrame:
    """The day of the year on which the rains began in three zones over 30 simulated seasons.

    Returns:
        One row for each zone and season.
    """
    generator = np.random.default_rng(4)
    centre = {"Coast": 290, "Plateau": 305, "Highlands": 318}
    return pd.DataFrame(
        [(zone, float(generator.normal(day, 11))) for zone, day in centre.items() for _ in range(30)],
        columns=["zone", "onset"],
    )


def planting_loss() -> pd.DataFrame:
    """The expected loss of a planting date, from a cost for every day of waiting and a cost for a failed crop.

    Returns:
        One row for each candidate day, with ``day`` and ``loss``.
    """
    day = np.arange(280, 336)
    failure = 1 / (1 + np.exp(-(305 - day) / 6.0))
    loss = 5.0 * failure + 0.08 * (day - 280)
    return pd.DataFrame({"day": day, "loss": loss})


def brier_skill() -> pd.DataFrame:
    """The Brier skill of two forecasts of the onset against climatology, by days ahead.

    Returns:
        One row for each lead and forecast.
    """
    lead = np.arange(1, 22)
    rows = [
        (name, day, top * np.exp(-day / scale) - 0.03)
        for name, top, scale in (("Seasonal outlook", 0.16, 10.0), ("Posterior", 0.34, 16.0))
        for day in lead
    ]
    return pd.DataFrame(rows, columns=["forecast", "lead", "skill"])


def dipole_seasons() -> pd.DataFrame:
    """The ocean dipole index and the delay of the onset in 40 simulated seasons.

    Returns:
        One row for each season, with a flag for the seasons whose onset was late by over eight days.
    """
    generator = np.random.default_rng(9)
    index = generator.normal(0, 0.45, 40)
    delay = -14 * index + generator.normal(0, 6, 40)
    return pd.DataFrame({"dipole": index, "delay": delay, "late": delay > 8})


def group_figures() -> dict[str, object]:
    """The figures of the page on groups and anomalies.

    Returns:
        Figure name to figure.
    """
    p_values = household_p_values()
    return {
        "case-group-index": pw.line(
            group_selection(),
            "groups",
            "silhouette",
            markers=True,
            notes=[(4.4, 0.5, "Best: 4 groups")],
            xlabel="Number of groups",
            ylabel="Silhouette index",
            size=SIZE,
        ),
        "case-group-pvalues": pw.histogram(
            p_values, "p_value", bins=20, expected="uniform", xlabel="P-value of the household", size=SIZE
        ),
        "case-group-flags": pw.bar(
            flagged_households(p_values["p_value"]), "rule", "flagged", ylabel="Households flagged", size=SIZE
        ),
        "case-group-detection": pw.line(
            detection_curves(),
            "size",
            "detected",
            by="detector",
            unit_interval=True,
            xlabel="Size of the anomaly, % of the peak",
            ylabel="Share detected",
            size=SIZE,
        ),
    }


def battery_figures() -> dict[str, object]:
    """The figures of the page on the end of life of a battery.

    Returns:
        Figure name to figure.
    """
    return {
        "case-battery-survival": pw.line(
            survival_curves(),
            "cycles",
            "survival",
            by="curve",
            lower="lower",
            upper="upper",
            subject="Posterior",
            dashed=["Warranty model"],
            unit_interval=True,
            reference=0.5,
            xlabel="Cycles",
            ylabel="Chance of survival",
            size=SIZE,
        ),
        "case-battery-value": pw.value_curves(replacement_value(), "ratio", "value", by="rule", size=SIZE),
        "case-battery-quotes": pw.forest(
            quoted_life(),
            "prior",
            "life",
            "low",
            "high",
            change=False,
            reference=1500.0,
            sort=False,
            decimals=0,
            xlabel="Quoted life, cycles",
            size=SIZE,
        ),
    }


def planting_figures() -> dict[str, object]:
    """The figures of the page on the planting date.

    Returns:
        Figure name to figure.
    """
    loss = planting_loss()
    best = loss.loc[loss["loss"].idxmin()]
    return {
        "case-rains-onset": pw.strip(onset_days(), "zone", "onset", ylabel="Onset, day of year", size=SIZE),
        "case-rains-loss": pw.line(
            loss,
            "day",
            "loss",
            from_zero=True,
            notes=[(float(best["day"]) - 9, float(best["loss"]) - 0.7, f"Best day {int(best['day'])}")],
            xlabel="Planting day of the year",
            ylabel="Expected loss",
            size=SIZE,
        ),
        "case-rains-skill": pw.line(
            brier_skill(),
            "lead",
            "skill",
            by="forecast",
            reference=0.0,
            subject="Posterior",
            label_ends=True,
            legend=False,
            xlabel="Days ahead",
            ylabel="Brier skill",
            size=SIZE,
        ),
        "case-rains-dipole": pw.scatter(
            dipole_seasons(),
            "dipole",
            "delay",
            highlight="late",
            xlabel="Dipole index",
            ylabel="Delay of the onset, days",
            size=SIZE,
        ),
    }


def case_figures() -> dict[str, object]:
    """Every figure of the three case pages.

    Returns:
        Figure name to figure.
    """
    return {**group_figures(), **battery_figures(), **planting_figures()}
