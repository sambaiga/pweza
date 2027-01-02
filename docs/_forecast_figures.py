"""The figures of the forecast examples page: a day and its spread, a distribution, a comparison, quantile levels."""

import numpy as np
import pandas as pd

import pweza as pw


def forecast_day() -> pd.DataFrame:
    """A synthetic net-load forecast of one day at half-hour steps, with four nested bands and the observed load.

    The spread is narrow at night and wide at midday, the shape a cloudy day gives a substation with solar generation.

    Returns:
        One row per half hour, with ``hour``, ``median``, the band edges ``lower_10`` to ``upper_10`` (10 to 90 %),
        ``lower_25``, ``upper_25``, ``lower_40``, ``upper_40`` and ``observed``.
    """
    generator = np.random.default_rng(1)
    hour = np.linspace(0.5, 24.0, 48)
    median = 38 - 22 * np.exp(-(((hour - 14.5) / 3.5) ** 2)) + 12 * np.exp(-(((hour - 22) / 1.5) ** 2))
    spread = np.where((hour > 9) & (hour < 18), 1.0, 0.35) + 0.2
    frame = pd.DataFrame({"hour": hour, "median": median, "observed": median + generator.normal(0, 4, hour.size)})
    for level, reach in (("10", 14), ("25", 9), ("40", 4)):
        frame[f"lower_{level}"] = median - reach * spread
        frame[f"upper_{level}"] = median + reach * spread
    return frame


def level_errors() -> pd.DataFrame:
    """Forecast errors at four levels of the low-voltage grid: the higher the level, the smaller the spread.

    Returns:
        One row per error, with ``error`` in kW and ``level``.
    """
    generator = np.random.default_rng(4)
    spreads = {"household": (0.4, 1.0), "feeder": (0.1, 0.5), "transformer": (-0.05, 0.3), "substation": (0.02, 0.15)}
    return pd.concat(
        [
            pd.DataFrame({"error": generator.normal(centre, spread, 400), "level": name})
            for name, (centre, spread) in spreads.items()
        ]
    )


def sky_samples() -> pd.DataFrame:
    """Net load at 14:00 on clear and on cloudy days of a substation with solar generation.

    Returns:
        One row per day, with ``sky`` and ``load``.
    """
    generator = np.random.default_rng(2)
    clear = np.clip(generator.gamma(2.2, 5.5, 400) - 1, 0, None)
    cloudy = generator.normal(27, 9, 400)
    return pd.DataFrame({"sky": ["clear sky"] * 400 + ["cloudy sky"] * 400, "load": np.concatenate([clear, cloudy])})


def level_paths() -> pd.DataFrame:
    """Nine learned quantile levels over a day, each drifting around its fixed level.

    Returns:
        One row per level and half hour, with ``hour``, ``level`` and ``slot``.
    """
    generator = np.random.default_rng(5)
    hour = np.linspace(1, 24, 48)
    rows = []
    for slot in range(1, 10):
        fixed = slot / 10
        drift = np.convolve(generator.normal(0, 0.02, hour.size + 4), np.ones(5) / 5, mode="valid")
        midday = 0.05 * np.exp(-(((hour - 13) / 3) ** 2)) * (slot - 5) / 4
        rows.append(pd.DataFrame({"hour": hour, "level": fixed + drift + midday, "slot": str(slot)}))
    return pd.concat(rows, ignore_index=True)


def dispersion_ratios() -> pd.DataFrame:
    """The ratio of the spread of the learned levels to the fixed ones, for each quantile slot of two datasets.

    Returns:
        One row per slot and dataset.
    """
    first = [3.9, 3.6, 3.3, 2.8, 2.15, 1.7, 1.75, 1.95, 2.45]
    second = [1.2, 1.22, 1.15, 1.16, 1.37, 1.6, 1.75, 1.9, 2.1]
    return pd.DataFrame(
        {
            "slot": list(range(1, 10)) * 2,
            "ratio": first + second,
            "dataset": ["Dataset A"] * 9 + ["Dataset B"] * 9,
        }
    )


def method_pairs() -> pd.DataFrame:
    """Adjusted p-values and score differences for every ordered pair of four methods.

    Returns:
        One row per ordered pair, with ``method``, ``other``, ``p`` and ``effect`` (the row method's score minus the
        column method's, so a negative effect means the row method has the lower error).
    """
    scores = {"BNN": 0.10, "Laplace": 0.30, "MLPQF": 0.05, "QR": 0.11}
    adjusted = {
        ("BNN", "Laplace"): 0.0001,
        ("BNN", "MLPQF"): 0.002,
        ("BNN", "QR"): 0.673,
        ("Laplace", "MLPQF"): 0.0001,
        ("Laplace", "QR"): 0.0001,
        ("MLPQF", "QR"): 0.0001,
    }
    rows = [
        (
            first,
            second,
            1.0 if first == second else adjusted.get((first, second), adjusted.get((second, first))),
            scores[first] - scores[second],
        )
        for first in scores
        for second in scores
    ]
    return pd.DataFrame(rows, columns=["method", "other", "p", "effect"])


def head_scores() -> pd.DataFrame:
    """Coverage-width efficiency of four prediction heads on two datasets, with an interval over the folds.

    Returns:
        One row per dataset and head, with the mean and the lower and upper ends of its interval.
    """
    frame = pd.DataFrame(
        {
            "dataset": ["MLVS-PT"] * 4 + ["MLVS-UK"] * 4,
            "head": ["BNN", "Laplace", "MLPQF", "QR"] * 2,
            "cwe": [0.61, 0.31, 0.84, 0.69, 0.71, 0.36, 0.83, 0.75],
            "spread": [0.09, 0.06, 0.03, 0.08, 0.09, 0.04, 0.03, 0.04],
        }
    )
    return frame.assign(lower=frame["cwe"] - frame["spread"], upper=frame["cwe"] + frame["spread"])


def contrast_days() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Two simulated days of one forecaster: one the outer band contains, one a passing cloud takes out of it.

    Both days share the median and the bands of ``forecast_day``. On the calm day the observed load scatters inside
    the outer band. On the disturbed day the load falls below the band while the cloud passes, between 11 and 15 h.

    Returns:
        The calm day and the disturbed day, each with the columns of ``forecast_day``.
    """
    calm = forecast_day()
    generator = np.random.default_rng(7)
    width = calm["upper_10"] - calm["median"]
    calm["observed"] = calm["median"] + generator.uniform(-0.8, 0.8, len(calm)) * width
    disturbed = calm.copy()
    cloud = (disturbed["hour"] > 11) & (disturbed["hour"] < 15)
    disturbed.loc[cloud, "observed"] = disturbed.loc[cloud, "lower_10"] - generator.uniform(2, 6, cloud.sum())
    return calm, disturbed


def share_inside(day: pd.DataFrame) -> float:
    """Share of the observed values that lie inside the outermost band of a forecast day.

    Args:
        day: A frame with ``observed``, ``lower_10`` and ``upper_10``.

    Returns:
        The share, between 0 and 1.
    """
    inside = (day["observed"] >= day["lower_10"]) & (day["observed"] <= day["upper_10"])
    return float(inside.mean())


def forecast_figures() -> dict[str, object]:
    """The figures of the forecast examples page.

    Returns:
        Figure name to figure.
    """
    day = forecast_day()
    bands = [("lower_10", "upper_10"), ("lower_25", "upper_25"), ("lower_40", "upper_40")]
    heads = pd.DataFrame(
        {
            "model": ["FPQR (98%)", "QR", "BNN (89%)", "Laplace (60%)"],
            "change": [-0.51, 0.0, 0.05, 2.10],
        }
    )
    calm, disturbed = contrast_days()
    shared = pw.shared_limits(
        *(frame[["lower_10", "upper_10", "observed"]].to_numpy().ravel() for frame in (calm, disturbed))
    )
    return {
        "forecast-calm-day": pw.fan(
            calm,
            "hour",
            "median",
            bands=bands,
            observed="observed",
            ticks=range(0, 25, 6),
            limits=shared,
            xlabel="Hour of the day",
            ylabel="Net load, kW",
            size="half",
        ),
        "forecast-disturbed-day": pw.fan(
            disturbed,
            "hour",
            "median",
            bands=bands,
            observed="observed",
            spans=[(11.0, 15.0)],
            notes=[(11.3, 52.0, "Passing cloud")],
            ticks=range(0, 25, 6),
            limits=shared,
            xlabel="Hour of the day",
            ylabel="Net load, kW",
            size="half",
        ),
        "forecast-window": pw.fan(
            day,
            "hour",
            "median",
            bands=bands[:2],
            spans=[(17.0, 23.0)],
            notes=[(17.3, 58.0, "Evening peak")],
            reference=0.0,
            ticks="hours",
            xlabel="Hour of the day",
            ylabel="Net load, kW",
            size="half",
        ),
        "forecast-significance": pw.significance(method_pairs(), "method", "other", "p", "effect", size="half"),
        "forecast-bars": pw.bar(
            head_scores(),
            "dataset",
            "cwe",
            by="head",
            lower="lower",
            upper="upper",
            ylabel="Coverage-width efficiency",
            size="half",
        ),
        "forecast-fan": pw.fan(
            day,
            "hour",
            "median",
            bands=bands,
            observed="observed",
            ticks=range(0, 25, 6),
            xlabel="Hour of the day",
            ylabel="Net load, kW",
            size="half",
        ),
        "forecast-widths": pw.fan(
            day,
            "hour",
            "median",
            bands=bands[:1],
            widths_at=[6, 14],
            unit="kW",
            ticks=range(0, 25, 6),
            xlabel="Hour of the day",
            ylabel="Net load, kW",
            size="half",
        ),
        "forecast-density": pw.density(
            sky_samples(), "load", by="sky", unit="kW", xlabel="Net load at 14:00, kW", size="half"
        ),
        "forecast-ridgeline": pw.ridgeline(
            level_errors(), "error", "level", band=(-0.5, 0.5), xlabel="Forecast error, kW", size="half"
        ),
        "forecast-heads": pw.change_bars(
            heads,
            "model",
            "change",
            subject="FPQR (98%)",
            reference="quantile regression",
            title="Winkler score",
            size="half",
        ),
        "forecast-levels": pw.line(
            level_paths(),
            "hour",
            "level",
            by="slot",
            uniform=True,
            colours=[pw.preset("ocean").palette.subject] * 9,
            reference=[slot / 10 for slot in range(1, 10)],
            legend=False,
            unit_interval=True,
            ticks=range(0, 25, 6),
            xlabel="Hour of the day",
            ylabel="Quantile level",
            size="half",
        ),
        "forecast-dispersion": pw.line(
            dispersion_ratios(),
            "slot",
            "ratio",
            by="dataset",
            subject="Dataset A",
            markers=True,
            reference=1.0,
            from_zero=True,
            label_ends=True,
            legend=False,
            xlabel="Quantile slot",
            ylabel="Dispersion ratio",
            size="half",
        ),
    }
