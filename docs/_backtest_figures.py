"""The figures of the backtest examples: the diagnostics of a backtest of probabilistic forecasters, and a slide."""

import numpy as np
import pandas as pd

import pweza as pw
from pweza.summaries import extremes, rescale, with_mean

METHODS = ["quantile regression", "learned grid", "conformal", "FPQR"]
DATASETS = ["Feeder A", "Feeder B", "Feeder C"]


def fold_windows() -> pd.DataFrame:
    """The windows of an expanding backtest of eight folds: train, validation and test.

    Returns:
        One row for each window, with ``fold``, ``part``, ``start`` and ``end``.
    """
    rows = []
    for fold in range(1, 9):
        cut = pd.Timestamp("2023-01-01") + pd.Timedelta(days=60 * fold)
        rows += [
            (fold, "train", pd.Timestamp("2022-01-01"), cut),
            (fold, "validation", cut, cut + pd.Timedelta(days=30)),
            (fold, "test", cut + pd.Timedelta(days=30), cut + pd.Timedelta(days=60)),
        ]
    return pd.DataFrame(rows, columns=["fold", "part", "start", "end"])


def fold_coverage() -> pd.DataFrame:
    """The coverage of a 90 % interval of four methods on each of eight test folds, with a repeat for each.

    Returns:
        One row for each method, fold and repeat.
    """
    generator = np.random.default_rng(11)
    bias = {"quantile regression": -0.05, "learned grid": -0.02, "conformal": 0.0, "FPQR": 0.01}
    rows = [
        (method, fold, 0.9 + shift + generator.normal(0, 0.025 if method != "conformal" else 0.012))
        for method, shift in bias.items()
        for fold in range(1, 9)
        for _ in range(3)
    ]
    return pd.DataFrame(rows, columns=["method", "fold", "coverage"])


def daily_scores() -> pd.DataFrame:
    """The daily Winkler score of four methods over 90 test days; a better method is also steadier.

    Returns:
        One row for each method and day.
    """
    generator = np.random.default_rng(5)
    level = {"quantile regression": (9.0, 3.0), "learned grid": (8.2, 2.4), "conformal": (8.6, 1.6), "FPQR": (7.4, 1.1)}
    return pd.DataFrame(
        [
            (method, day, float(generator.gamma(shape=(centre / spread) ** 2, scale=spread**2 / centre)))
            for method, (centre, spread) in level.items()
            for day in range(90)
        ],
        columns=["method", "day", "winkler"],
    )


def dataset_summary() -> pd.DataFrame:
    """The mean Winkler score of each method on three feeders, whose scores differ in scale.

    Returns:
        One row for each feeder and method.
    """
    generator = np.random.default_rng(8)
    scale = {"Feeder A": 40.0, "Feeder B": 9.0, "Feeder C": 3.0}
    gain = {"quantile regression": 1.0, "learned grid": 0.93, "conformal": 0.95, "FPQR": 0.85}
    return pd.DataFrame(
        [
            (dataset, method, scale[dataset] * factor * (1 + generator.normal(0, 0.03)))
            for dataset in DATASETS
            for method, factor in gain.items()
        ],
        columns=["dataset", "method", "winkler"],
    )


def effects() -> pd.DataFrame:
    """The change in Winkler score against quantile regression, with a bootstrap interval and the seed noise.

    Returns:
        One row for each method.
    """
    return pd.DataFrame(
        {
            "method": ["FPQR", "Learned grid", "Conformal", "Uniform grid", "Laplace"],
            "change": [-12.5, -5.1, -1.4, 0.6, 7.9],
            "low": [-14.0, -7.3, -3.6, -1.5, 5.2],
            "high": [-11.0, -2.9, 0.8, 2.7, 10.4],
            "noise": [1.0, 1.2, 1.4, np.nan, 1.1],
        }
    )


def reliability_curves() -> pd.DataFrame:
    """The observed frequency of nine nominal quantile levels for a raw forecast and a recalibrated one.

    Returns:
        One row for each level and forecast.
    """
    level = np.linspace(0.1, 0.9, 9)
    return pd.concat(
        [
            pd.DataFrame(
                {"level": level, "observed": np.clip(level + shift * np.sin(np.pi * level), 0, 1), "forecast": name}
            )
            for name, shift in (("raw", 0.11), ("recalibrated", 0.015))
        ]
    )


def interval_table() -> pd.DataFrame:
    """The coverage and the normalised width of the intervals of three methods at three nominal levels.

    Returns:
        One row for each method and level.
    """
    rows = [
        (method, level, min(level + shift, 0.995), width * level**2)
        for method, shift, width in (("quantile regression", -0.05, 1.0), ("FPQR", 0.0, 0.8), ("conformal", 0.03, 1.2))
        for level in (0.8, 0.9, 0.98)
    ]
    return pd.DataFrame(rows, columns=["method", "level", "coverage", "width"])


def winner_tests() -> pd.DataFrame:
    """Simulated adjusted p-values of a test of two methods on six feeders and four scores, with the winner of each.

    Returns:
        One row per feeder and score, with ``feeder``, ``score``, ``p`` and ``winner``, which is the method that is
        significantly better at the 5 % level or ``"Neither"``.
    """
    generator = np.random.default_rng(9)
    feeders = [f"Feeder {name}" for name in "ABCDEF"]
    scores = ["CRPS", "Winkler", "CWE", "NRMSE"]
    rows = []
    for feeder in feeders:
        for score in scores:
            p_value = float(np.round(generator.beta(0.4, 1.6), 2))
            repaired = generator.random() < 0.6
            winner = ("Repaired better" if repaired else "Baseline better") if p_value < 0.05 else "Neither"
            rows.append((feeder, score, p_value, winner))
    return pd.DataFrame(rows, columns=["feeder", "score", "p", "winner"])


def backtest_figures() -> dict[str, object]:
    """The figures of the backtest diagnostics example.

    Returns:
        Figure name to figure.
    """
    scores = daily_scores()
    summary = dataset_summary().assign(rescaled=lambda table: rescale(table, "dataset", "winkler"))
    best = extremes(scores, "method", "winkler")
    palette = pw.preset("ocean").palette
    return {
        "backtest-winners": pw.heatmap(
            winner_tests(),
            "score",
            "feeder",
            "p",
            fill_by="winner",
            colours={
                "Repaired better": palette.subject,
                "Baseline better": palette.highlight,
                "Neither": palette.grey,
            },
            size="half",
        ),
        "folds-backtest": pw.folds(fold_windows(), "fold", "part", "start", "end", size="half"),
        "heatmap-coverage": pw.heatmap(
            with_mean(fold_coverage(), "method", "fold", "coverage", target=0.9),
            "fold",
            "method",
            "coverage",
            scale="coverage",
            centre=0.9,
            xlabel="Test fold",
            ylabel="",
            size="two_thirds",
        ),
        "dumbbell-extremes": pw.dumbbell(best, "method", "worst", "best", xlabel="Daily Winkler score", size="half"),
        "bar-rescaled": pw.bar(
            summary,
            "dataset",
            "rescaled",
            by="method",
            colours=[palette.grey, palette.support, palette.ink, palette.subject],
            ylabel="Rescaled score, 1 is best",
            size="two_thirds",
        ),
        "forest-effects": pw.forest(
            effects(),
            "method",
            "change",
            "low",
            "high",
            noise="noise",
            xlabel="Change in Winkler score, %",
            size="half",
        ),
        "reliability-curves": pw.reliability(
            reliability_curves(), "level", "observed", by="forecast", xlabel="Nominal quantile level", size="half"
        ),
        "coverage-width-tradeoff": pw.coverage_width(
            interval_table(), "width", "coverage", "level", "method", xlabel="Normalised width", size="half"
        ),
    }


def slide_figures() -> dict[str, object]:
    """The figures of the slide example: the same charts at the size of a slide, one on the dark preset.

    Returns:
        Figure name to figure.
    """
    from _forecast_figures import forecast_day, level_errors

    day = forecast_day()
    heads = pd.DataFrame(
        {
            "model": ["FPQR (98%)", "Quantile regression", "BNN (89%)", "Laplace (60%)"],
            "change": [-0.51, 0.0, 0.05, 2.10],
        }
    )
    return {
        "slide-forecast": pw.fan(
            day,
            "hour",
            "median",
            bands=[("lower_10", "upper_10"), ("lower_25", "upper_25"), ("lower_40", "upper_40")],
            xticks="hours",
            xlabel="Hour of the day",
            ylabel="Net load, kW",
            size="slide",
        ),
        "slide-ridgeline": pw.ridgeline(
            level_errors(), "error", "level", band=(-0.5, 0.5), xlabel="Forecast error, kW", size="slide", style="night"
        ),
        "slide-change": pw.change_bars(
            heads, "model", "change", subject="FPQR (98%)", reference="quantile regression", size="slide", style="night"
        ),
    }
