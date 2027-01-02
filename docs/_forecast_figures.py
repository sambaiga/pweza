"""The figures of the forecast examples page: a day and its spread, a distribution, a comparison, quantile levels."""

import numpy as np
import pandas as pd

import pweza as pw
from pweza import summaries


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


TAIL_LEVEL = 0.01  # the share of days whose error the tail quantile leaves above it


def tail_errors() -> pd.DataFrame:
    """Absolute errors of two simulated forecasters of net load: one with a light tail and one with a heavy tail.

    Both have the same typical error; the heavy one has rare large errors, such as a cloud that the forecaster missed.

    Returns:
        One row per day and model, with ``model`` and ``error`` in kW.
    """
    generator = np.random.default_rng(11)
    light = np.abs(generator.normal(0, 2.0, 3000))
    heavy = np.abs(generator.standard_t(3, 3000)) * 2.0 / 1.2
    return pd.DataFrame(
        {"model": ["light tail"] * 3000 + ["heavy tail"] * 3000, "error": np.concatenate([light, heavy])}
    )


def tail_curves() -> pd.DataFrame:
    """The share of days on which each model's error exceeds a size, for the sizes the models made.

    Returns:
        One row per day and model, with ``model``, ``error`` and ``probability``, without the largest error of each
        model, whose exceedance is zero and cannot be drawn on a logarithmic axis.
    """
    curves = summaries.cumulative(tail_errors(), "error", by="model", survival=True)
    return curves[curves["probability"] > 0]


def tail_quantiles() -> dict[str, float]:
    """The error that one day in a hundred exceeds, for each model.

    Returns:
        Model name to the ``1 - TAIL_LEVEL`` quantile of its error, in kW.
    """
    errors = tail_errors()
    return {name: float(np.quantile(part["error"], 1 - TAIL_LEVEL)) for name, part in errors.groupby("model")}


def quantile_steps(levels: int = 20) -> tuple[pd.DataFrame, float]:
    """The quantile function of the observed net load and of a forecast that is too narrow, as staircases.

    Each function is given at ``levels`` equally spaced probabilities, and the first value is repeated at
    probability 0 so that the staircase covers the whole range. The band between the functions is the gap; its mean
    height is the Wasserstein distance of order 1 between the two distributions.

    Args:
        levels: The number of probability levels.

    Returns:
        The frame, with ``probability``, ``load``, ``series`` and the band edges ``low`` and ``high`` on the observed
        rows, and the mean gap in kW.
    """
    generator = np.random.default_rng(3)
    probability = np.arange(1, levels + 1) / levels
    observed = np.quantile(generator.gamma(6.0, 4.0, 5000), probability - 0.5 / levels)
    forecast = np.quantile(generator.normal(24.0, 6.0, 5000), probability - 0.5 / levels)
    steps = np.insert(probability, 0, 0.0)
    rows = []
    for name, values in (("observed", observed), ("forecast", forecast)):
        rows.append(pd.DataFrame({"probability": steps, "load": np.insert(values, 0, values[0]), "series": name}))
    frame = pd.concat(rows, ignore_index=True)
    both = np.vstack([np.insert(observed, 0, observed[0]), np.insert(forecast, 0, forecast[0])])
    frame["low"] = np.where(frame["series"] == "observed", np.tile(both.min(axis=0), 2), np.nan)
    frame["high"] = np.where(frame["series"] == "observed", np.tile(both.max(axis=0), 2), np.nan)
    return frame, float(np.abs(observed - forecast).mean())


def coverage_intervals() -> pd.DataFrame:
    """The coverage of the nominal 90 % interval on five simulated feeders, for two methods, with 95 % intervals.

    The baseline, quantile regression, undercovers on every feeder; the repaired method stays near the nominal level.
    Each coverage is the share of 400 test days inside the interval, with a normal-approximation interval.

    Returns:
        One row per feeder and method, with ``feeder``, ``method``, ``coverage``, ``low`` and ``high``.
    """
    generator = np.random.default_rng(5)
    days = 400
    rows = []
    for feeder in ("Feeder A", "Feeder B", "Feeder C", "Feeder D", "Feeder E"):
        for method, centre in (("repaired", 0.895), ("quantile regression", 0.80)):
            share = float(np.clip(generator.normal(centre, 0.02), 0.5, 0.99))
            reach = 1.96 * np.sqrt(share * (1 - share) / days)
            rows.append((feeder, method, share, share - reach, share + reach))
    return pd.DataFrame(rows, columns=["feeder", "method", "coverage", "low", "high"])


def feature_importance() -> pd.DataFrame:
    """Share of the error reduction that each input of a synthetic load model accounts for.

    Returns:
        One row per input, with ``feature`` and ``importance`` in per cent.
    """
    names = ["Temperature", "Lagged load", "Hour of day", "Holiday", "Wind", "Cloud cover", "Humidity"]
    return pd.DataFrame({"feature": names, "importance": [18.2, 31.5, 22.4, 6.1, 4.3, 9.8, 2.9]})


def error_steps() -> pd.DataFrame:
    """The NRMSE of a synthetic forecaster as inputs and a loss are added one at a time, and the level reached.

    Returns:
        One row per step, with ``step`` and ``nrmse``: the two levels and the four changes between them.
    """
    steps = ["Persistence", "Add lagged load", "Add weather", "Add calendar", "Use a quantile loss", "Tuned model"]
    return pd.DataFrame({"step": steps, "nrmse": [0.36, -0.09, -0.05, -0.03, 0.02, 0.21]})


def slope_errors() -> pd.DataFrame:
    """The NRMSE of four simulated methods in two years, for a line from one year to the next.

    Returns:
        One row per method and year, with ``method``, ``year`` and ``nrmse``.
    """
    before = {"Persistence": 0.36, "Linear": 0.29, "Gradient boosting": 0.26, "Neural": 0.27}
    after = {"Persistence": 0.35, "Linear": 0.28, "Gradient boosting": 0.24, "Neural": 0.19}
    rows = [(name, year, values[name]) for year, values in ((2023, before), (2024, after)) for name in before]
    return pd.DataFrame(rows, columns=["method", "year", "nrmse"])


def residual_samples() -> pd.DataFrame:
    """Signed errors of two simulated forecasters of net load: one symmetric, one skewed by cloud on solar generation.

    Returns:
        One row per day and forecaster, with ``model`` and ``error`` in kW.
    """
    generator = np.random.default_rng(31)
    skewed = generator.gamma(1.6, 1.4, 1500) - 1.6 * 1.4
    return pd.DataFrame(
        {
            "model": ["Linear"] * 1500 + ["Boosting"] * 1500,
            "error": np.concatenate([generator.normal(0.0, 2.0, 1500), skewed]),
        }
    )


def bracket_scores() -> pd.DataFrame:
    """Mean NRMSE of four simulated forecasters over the folds of a backtest, with the range over the folds.

    Returns:
        One row per model, with ``model``, ``nrmse``, ``lower`` and ``upper`` in percent.
    """
    return pd.DataFrame(
        {
            "model": ["Persistence", "Seasonal naive", "Boosting", "Neural"],
            "nrmse": [12.1, 9.4, 6.8, 6.1],
            "lower": [11.2, 8.7, 6.2, 5.6],
            "upper": [13.0, 10.1, 7.4, 6.6],
        }
    )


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
    steps, gap = quantile_steps()
    tail_day = tail_quantiles()["heavy tail"]
    calm, disturbed = contrast_days()
    shared = pw.shared_limits(
        *(frame[["lower_10", "upper_10", "observed"]].to_numpy().ravel() for frame in (calm, disturbed))
    )
    return {
        "forecast-qq": pw.scatter(
            summaries.quantile_pairs(residual_samples(), "error", by="model", levels=50),
            "theoretical",
            "sample",
            by="model",
            identity=True,
            xlabel="Normal quantile",
            ylabel="Standardised error quantile",
            size="half",
        ),
        "forecast-brackets": pw.bar(
            bracket_scores(),
            "model",
            "nrmse",
            lower="lower",
            upper="upper",
            brackets=[
                ("Boosting", "Neural", "p = 0.03"),
                ("Seasonal naive", "Neural", "p < 0.001"),
                ("Persistence", "Neural", "p < 0.001"),
            ],
            xlabel="",
            ylabel="NRMSE, %",
            size="column",
        ),
        "forecast-slope": pw.line(
            slope_errors(),
            "year",
            "nrmse",
            by="method",
            subject="Neural",
            markers=True,
            label_ends=True,
            legend=False,
            xticks=[2023, 2024],
            xlabel="Year",
            ylabel="NRMSE",
            size="half",
        ),
        "forecast-ranking": pw.ranking(
            feature_importance(),
            "feature",
            "importance",
            highlight=["Lagged load"],
            xlabel="Importance, %",
            size="half",
        ),
        "forecast-waterfall": pw.waterfall(
            error_steps(),
            "step",
            "nrmse",
            totals=["Persistence", "Tuned model"],
            decimals=2,
            xlabel="NRMSE",
            size="half",
        ),
        "forecast-coverage-intervals": pw.intervals(
            coverage_intervals(),
            "feeder",
            "coverage",
            "low",
            "high",
            by="method",
            hollow=["quantile regression"],
            colours=[pw.preset("ocean").palette.subject, pw.preset("ocean").palette.grey_dark],
            reference=0.9,
            xlabel="Coverage of the 90 % interval",
            size="half",
        ),
        "forecast-calm-day": pw.fan(
            calm,
            "hour",
            "median",
            bands=bands,
            observed="observed",
            xticks=range(0, 25, 6),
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
            xticks=range(0, 25, 6),
            limits=shared,
            xlabel="Hour of the day",
            ylabel="Net load, kW",
            size="half",
        ),
        "forecast-tail": pw.line(
            tail_curves(),
            "error",
            "probability",
            by="model",
            subject="heavy tail",
            log=True,
            reference=TAIL_LEVEL,
            notes=[(tail_day + 2.0, TAIL_LEVEL * 1.8, "One day in a hundred")],
            legend=True,
            xlabel="Absolute error, kW",
            ylabel="Share of days above",
            size="half",
        ),
        "forecast-quantile-steps": pw.line(
            steps,
            "probability",
            "load",
            by="series",
            subject="forecast",
            dashed=["observed"],
            lower="low",
            upper="high",
            step="pre",
            notes=[(0.08, 44.0, f"Mean gap {gap:.1f} kW")],
            xticks=[0, 0.25, 0.5, 0.75, 1],
            xlabel="Probability",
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
            xticks="hours",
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
            xticks=range(0, 25, 6),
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
            xticks=range(0, 25, 6),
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
            xticks=range(0, 25, 6),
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
