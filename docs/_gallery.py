"""The gallery of the documentation: every chart on every engine, drawn from small synthetic data of a feeder."""

from pathlib import Path

from _alt import alt_for, alt_texts
from _backtest_figures import effects, fold_windows, reliability_curves
from _forecast_figures import error_steps, feature_importance, forecast_day, level_errors
import numpy as np
import pandas as pd

import pweza as pw
from pweza.diagrams import Bar, Lane, Milestone, Stage, Step
from pweza.diagrams.arrange import flow_layout
from pweza.summaries import autocorrelation, correlations, rank_by_condition, rescale

BACKENDS = ("letsplot", "plotnine", "matplotlib")
GALLERY_SIZE = "half"  # the size of the worked figures, so type is the same size on every page


def feeder_day() -> pd.DataFrame:
    """Observed and forecast net load of one synthetic feeder day, with a 90 % interval around the forecast.

    Returns:
        One row per hour and series, with ``hour``, ``load``, ``lower``, ``upper`` and ``series``.
    """
    hours = np.arange(24)
    observed = 52 + 18 * np.sin((hours - 6) / 24 * 2 * np.pi) + 4 * np.sin(hours / 3)
    forecast = 52 + 18 * np.sin((hours - 6) / 24 * 2 * np.pi)
    frame = pd.DataFrame({"hour": hours, "load": observed, "series": "observed"})
    predicted = pd.DataFrame(
        {"hour": hours, "load": forecast, "series": "forecast", "lower": forecast - 7, "upper": forecast + 7}
    )
    return pd.concat([frame, predicted], ignore_index=True)


def model_scores() -> pd.DataFrame:
    """NRMSE of three models on two synthetic feeders.

    Returns:
        One row per model and feeder.
    """
    return pd.DataFrame(
        {
            "model": ["persistence", "linear", "neural"] * 2,
            "feeder": ["feeder a"] * 3 + ["feeder b"] * 3,
            "nrmse": [0.31, 0.22, 0.18, 0.36, 0.27, 0.21],
        }
    )


def skill_matrix() -> pd.DataFrame:
    """Skill over persistence by model and forecast horizon.

    Returns:
        One row per tile.
    """
    horizons = ["1 h", "6 h", "12 h", "24 h"]
    values = {
        "linear": [0.05, 0.10, 0.14, 0.20],
        "neural": [0.09, 0.18, 0.25, 0.31],
        "ensemble": [0.11, 0.21, 0.28, 0.34],
    }
    rows = [
        (model, horizon, value)
        for model, scores in values.items()
        for horizon, value in zip(horizons, scores, strict=True)
    ]
    return pd.DataFrame(rows, columns=["model", "horizon", "skill"])


def feeder_crps() -> pd.DataFrame:
    """CRPS of a baseline and a method on four feeders.

    Returns:
        One row per feeder.
    """
    return pd.DataFrame(
        {
            "feeder": ["feeder a", "feeder b", "feeder c", "feeder d"],
            "persistence": [3.4, 4.1, 2.6, 3.9],
            "method": [2.2, 3.2, 2.5, 2.8],
        }
    )


def skill_change() -> pd.DataFrame:
    """Change in skill of two models against the linear model, by forecast horizon.

    Returns:
        One row per tile, with negative and positive changes about zero.
    """
    horizons = ["1 h", "6 h", "12 h", "24 h"]
    values = {"persistence": [-0.05, -0.10, -0.14, -0.20], "neural": [0.04, 0.08, 0.11, 0.11]}
    rows = [
        (model, horizon, value)
        for model, changes in values.items()
        for horizon, value in zip(horizons, changes, strict=True)
    ]
    return pd.DataFrame(rows, columns=["model", "horizon", "change"])


def fold_errors() -> pd.DataFrame:
    """NRMSE of three models in each of eight validation folds.

    Returns:
        One row per model and fold.
    """
    generator = np.random.default_rng(7)
    centres = {"persistence": 0.32, "linear": 0.24, "neural": 0.19}
    rows = [(model, error) for model, centre in centres.items() for error in generator.normal(centre, 0.025, 8)]
    return pd.DataFrame(rows, columns=["model", "nrmse"])


def horizon_errors() -> pd.DataFrame:
    """Absolute day-ahead error of a forecaster at four horizons, 60 days each, skewed and wider as the horizon grows.

    Returns:
        One row per day and horizon, with ``horizon`` and ``error`` in kW.
    """
    generator = np.random.default_rng(21)
    scales = {"1 hour": 0.5, "6 hours": 0.9, "24 hours": 1.5, "48 hours": 2.1}
    return pd.DataFrame(
        [(horizon, error) for horizon, scale in scales.items() for error in generator.gamma(2.0, scale, 60)],
        columns=["horizon", "error"],
    )


def load_by_day_type() -> pd.DataFrame:
    """Peak feeder load on weekdays and on weekends, for a density.

    Returns:
        One row for each day, with ``day_type`` and ``load``.
    """
    generator = np.random.default_rng(11)
    weekday = generator.normal(64, 7, 300)
    weekend = generator.normal(48, 9, 300)
    return pd.DataFrame({"day_type": ["weekday"] * 300 + ["weekend"] * 300, "load": np.concatenate([weekday, weekend])})


def model_pairs() -> pd.DataFrame:
    """Adjusted p-values and score differences for every ordered pair of four models.

    Returns:
        One row for each ordered pair, with ``model``, ``other``, ``p`` and ``effect``.
    """
    scores = {"persistence": 0.32, "linear": 0.24, "neural": 0.19, "ensemble": 0.18}
    adjusted = {
        ("persistence", "linear"): 0.0004,
        ("persistence", "neural"): 0.0001,
        ("persistence", "ensemble"): 0.0001,
        ("linear", "neural"): 0.009,
        ("linear", "ensemble"): 0.004,
        ("neural", "ensemble"): 0.41,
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
    return pd.DataFrame(rows, columns=["model", "other", "p", "effect"])


def interval_rows() -> pd.DataFrame:
    """Coverage and normalised width of two interval methods at three nominal levels.

    Returns:
        One row for each method and level.
    """
    rows = [
        (method, level, min(level + shift, 0.995), width * level**2)
        for method, shift, width in (("quantile", -0.04, 1.0), ("conformal", 0.02, 1.15))
        for level in (0.5, 0.8, 0.95)
    ]
    return pd.DataFrame(rows, columns=["method", "level", "coverage", "width"])


def feeder_winkler() -> pd.DataFrame:
    """Mean Winkler score of three methods on three feeders whose scores differ in scale.

    Returns:
        One row for each feeder and method, with the score rescaled so that 1 is the best method of the feeder.
    """
    scale = {"feeder a": 36.0, "feeder b": 11.0, "feeder c": 4.0}
    gain = {"persistence": 1.0, "linear": 0.82, "neural": 0.7}
    frame = pd.DataFrame(
        [(feeder, method, scale[feeder] * factor) for feeder in scale for method, factor in gain.items()],
        columns=["feeder", "method", "winkler"],
    )
    return frame.assign(rescaled=rescale(frame, "feeder", "winkler"))


def pit_values() -> pd.DataFrame:
    """Probability integral transform values of a forecast whose intervals are a little too narrow.

    Returns:
        One row for each outcome, with ``pit`` between 0 and 1.
    """
    generator = np.random.default_rng(4)
    centre = generator.uniform(0, 1, 360)
    tails = np.concatenate([generator.beta(0.55, 3.5, 70), 1 - generator.beta(0.55, 3.5, 70)])
    return pd.DataFrame({"pit": np.concatenate([centre, tails])})


def hourly_load_autocorrelation() -> pd.DataFrame:
    """The autocorrelation to one week of the hourly load of a simulated feeder over sixty days.

    Returns:
        One row for each lag from 0 to 168 hours, with ``lag`` and ``acf``.
    """
    generator = np.random.default_rng(3)
    hours = np.arange(24 * 60)
    load = (
        10 + 3 * np.sin(2 * np.pi * hours / 24) + np.sin(2 * np.pi * hours / 168) + generator.normal(0, 0.8, len(hours))
    )
    return autocorrelation(load, 24 * 7)


def window_ranks() -> pd.DataFrame:
    """The rank of eight simulated models under two test windows and two backtests.

    Returns:
        One row for each model and window, with ``window``, ``model``, ``mae`` and ``rank``.
    """
    generator = np.random.default_rng(5)
    models = ["RNN", "N-BEATS", "CatBoost", "TFT", "Linear reg.", "ARIMA", "MSTL", "S-Naive"]
    windows = ["Test 1", "Test 2", "Expanding", "Rolling"]
    level = np.array([1.2, 1.0, 0.8, 1.1, 1.5, 1.7, 1.9, 2.2])
    rows = [
        (window, model, base + generator.normal(0, 0.35))
        for window in windows
        for model, base in zip(models, level, strict=True)
    ]
    return rank_by_condition(pd.DataFrame(rows, columns=["window", "model", "mae"]), "window", "model", "mae")


def apparent_power() -> pd.DataFrame:
    """Active and reactive power of a simulated transformer over 1,500 half-hours, most of them inside its rating.

    Returns:
        One row for each half-hour, with ``active`` in kW and ``reactive`` in kvar.
    """
    generator = np.random.default_rng(7)
    active = generator.gamma(3, 22, 1500) - 10 + generator.normal(0, 8, 1500)
    reactive = np.clip(0.55 * (140 - active) + generator.normal(0, 14, 1500), 0, None) * (active < 250)
    return pd.DataFrame({"active": active, "reactive": reactive + generator.normal(0, 3, 1500)})


def paired_errors() -> pd.DataFrame:
    """Simulated day-ahead errors of two neighbouring feeders, correlated in winter and nearly independent in summer.

    Returns:
        One row for each day, with ``feeder_a`` and ``feeder_b`` in kW and the ``season``.
    """
    generator = np.random.default_rng(11)
    winter = generator.multivariate_normal([0.0, 0.0], [[9.0, 6.3], [6.3, 9.0]], 150)
    summer = generator.multivariate_normal([1.0, -0.5], [[4.0, 0.4], [0.4, 6.0]], 150)
    frame = pd.DataFrame(np.vstack([winter, summer]), columns=["feeder_a", "feeder_b"])
    return frame.assign(season=["winter"] * 150 + ["summer"] * 150)


def paired_intervals() -> pd.DataFrame:
    """Coverage of a 90 % interval with its 95 % interval on three synthetic feeders, for a baseline and a method.

    Returns:
        One row per feeder and method, with ``feeder``, ``method``, ``coverage``, ``low`` and ``high``.
    """
    rows = []
    for feeder, baseline, method in (("Feeder a", 0.81, 0.89), ("Feeder b", 0.78, 0.91), ("Feeder c", 0.84, 0.88)):
        for name, value in (("method", method), ("baseline", baseline)):
            reach = 1.96 * np.sqrt(value * (1 - value) / 300)
            rows.append((feeder, name, value, value - reach, value + reach))
    return pd.DataFrame(rows, columns=["feeder", "method", "coverage", "low", "high"])


def feeder_errors(season: str) -> pd.DataFrame:
    """Simulated day-ahead errors of four feeders of one substation, tied together more in winter than in summer.

    Args:
        season: ``"winter"`` or ``"summer"``.

    Returns:
        One row for each of 300 days, with the errors of the four feeders in kW.
    """
    strength = {"winter": 0.7, "summer": 0.15}[season]
    shared = np.full((4, 4), strength) + np.diag([1 - strength] * 4)
    shared[3, :3] = shared[:3, 3] = -0.3 * strength
    generator = np.random.default_rng(23)
    values = generator.multivariate_normal(np.zeros(4), 9.0 * shared, 300)
    return pd.DataFrame(values, columns=["north", "market", "school", "farm"])


def score_surface() -> pd.DataFrame:
    """A simulated score of a forecast over two dispersions, lowest where the forecast matches the reference.

    Returns:
        One row for each point of a 40 by 40 grid, with ``forecast``, ``reference`` and ``score``.
    """
    grid = np.linspace(0.3, 3.0, 40)
    forecast, reference = np.meshgrid(grid, grid)
    score = 1.0 - 0.8 * np.exp(-((np.log(forecast)) ** 2 + (np.log(reference) - 0.1) ** 2) / 0.6)
    score = score + 0.15 * (np.log(forecast) - np.log(reference)) ** 2
    return pd.DataFrame({"forecast": forecast.ravel(), "reference": reference.ravel(), "score": score.ravel()})


def daily_peaks() -> pd.DataFrame:
    """Observed and forecast peak load of a feeder on weekdays and weekends, with the largest errors flagged.

    Returns:
        One row for each day, with ``observed``, ``forecast``, ``day_type`` and ``large_error``.
    """
    generator = np.random.default_rng(6)
    observed = np.concatenate([generator.normal(64, 7, 40), generator.normal(46, 6, 22)])
    forecast = observed + generator.normal(0, 3.2, observed.size)
    error = np.abs(forecast - observed)
    return pd.DataFrame(
        {
            "observed": observed,
            "forecast": forecast,
            "day_type": ["weekday"] * 40 + ["weekend"] * 22,
            "large_error": error > np.quantile(error, 0.92),
        }
    )


def value_by_ratio() -> pd.DataFrame:
    """Relative value of three forecasts of a feeder overload against the cost-loss ratio of the user.

    Returns:
        One row for each ratio and forecast, with ``ratio``, ``value`` and ``model``.
    """
    ratios = np.logspace(-2, 0, 40)
    peaks = {"persistence": (0.32, 0.30, 0.55), "linear": (0.55, 0.22, 0.50), "neural": (0.72, 0.18, 0.55)}
    rows = [
        (model, ratio, peak * np.exp(-((np.log10(ratio / centre)) ** 2) / (2 * width**2)) - 0.04)
        for model, (peak, centre, width) in peaks.items()
        for ratio in ratios
    ]
    return pd.DataFrame(rows, columns=["model", "ratio", "value"])


def charts(backend: str) -> dict[str, object]:
    """Every chart of the gallery on one engine.

    Args:
        backend: The engine name.

    Returns:
        Chart name to figure.
    """
    return {
        "line": pw.line(
            feeder_day(),
            "hour",
            "load",
            by="series",
            lower="lower",
            upper="upper",
            ylabel="Net load (kW)",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "line-labelled": pw.line(
            feeder_day(),
            "hour",
            "load",
            by="series",
            label_ends=True,
            legend=False,
            ylabel="Net load (kW)",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "bar": pw.bar(
            model_scores(),
            "model",
            "nrmse",
            by="feeder",
            ylabel="NRMSE",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "heatmap": pw.heatmap(
            skill_matrix(),
            "horizon",
            "model",
            "skill",
            xlabel="Forecast horizon",
            ylabel="",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "heatmap-diverging": pw.heatmap(
            skill_change(),
            "horizon",
            "model",
            "change",
            scale="diverging",
            xlabel="Forecast horizon",
            ylabel="",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "heatmap-correlation-winter": pw.heatmap(
            correlations(feeder_errors("winter"), ["north", "market", "school", "farm"]),
            "column",
            "row",
            "correlation",
            scale="diverging",
            xlabel="Feeder",
            ylabel="Feeder",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "heatmap-correlation-summer": pw.heatmap(
            correlations(feeder_errors("summer"), ["north", "market", "school", "farm"]),
            "column",
            "row",
            "correlation",
            scale="diverging",
            xlabel="Feeder",
            ylabel="Feeder",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "dumbbell": pw.dumbbell(
            feeder_crps(),
            "feeder",
            "persistence",
            "method",
            xlabel="CRPS (kW)",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "strip": pw.strip(
            fold_errors(),
            "model",
            "nrmse",
            ylabel="NRMSE per fold",
            xlabel="",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "raincloud": pw.strip(
            horizon_errors(),
            "horizon",
            "error",
            clouds=True,
            boxes=True,
            ylabel="Absolute error (kW)",
            xlabel="Horizon",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "fan": pw.fan(
            forecast_day(),
            "hour",
            "median",
            bands=[("lower_10", "upper_10"), ("lower_25", "upper_25"), ("lower_40", "upper_40")],
            observed="observed",
            ticks="hours",
            xlabel="Hour of the day",
            ylabel="Net load (kW)",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "ridgeline": pw.ridgeline(
            level_errors(),
            "error",
            "level",
            band=(-0.5, 0.5),
            xlabel="Forecast error (kW)",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "forest": pw.forest(
            effects(),
            "method",
            "change",
            "low",
            "high",
            noise="noise",
            xlabel="Change in Winkler score (%)",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "intervals": pw.intervals(
            paired_intervals(),
            "feeder",
            "coverage",
            "low",
            "high",
            by="method",
            hollow=["baseline"],
            reference=0.9,
            xlabel="Coverage of the 90 % interval",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "ranking": pw.ranking(
            feature_importance(),
            "feature",
            "importance",
            highlight=["Lagged load"],
            xlabel="Importance, %",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "waterfall": pw.waterfall(
            error_steps(),
            "step",
            "nrmse",
            totals=["Persistence", "Tuned model"],
            decimals=2,
            xlabel="NRMSE",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "reliability": pw.reliability(
            reliability_curves(),
            "level",
            "observed",
            by="forecast",
            xlabel="Nominal quantile level",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "folds": pw.folds(fold_windows(), "fold", "part", "start", "end", backend=backend, size=GALLERY_SIZE),
        "line-annotated": pw.line(
            feeder_day(),
            "hour",
            "load",
            by="series",
            spans=[(17.0, 22.0)],
            notes=[(17.3, 68.0, "Evening peak")],
            ticks="hours",
            xlabel="Hour of the day",
            ylabel="Net load (kW)",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "density": pw.density(
            load_by_day_type(),
            "load",
            by="day_type",
            unit="kW",
            xlabel="Peak feeder load (kW)",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "significance": pw.significance(
            model_pairs(), "model", "other", "p", "effect", backend=backend, size=GALLERY_SIZE
        ),
        "coverage-width": pw.coverage_width(
            interval_rows(),
            "width",
            "coverage",
            "level",
            "method",
            xlabel="Normalised width",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "histogram": pw.histogram(
            pit_values(),
            "pit",
            bins=10,
            span=(0, 1),
            expected="uniform",
            expected_label="Uniform",
            xlabel="Probability integral transform",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "scatter": pw.scatter(
            daily_peaks(),
            "observed",
            "forecast",
            by="day_type",
            highlight="large_error",
            identity=True,
            xlabel="Observed peak load (kW)",
            ylabel="Forecast peak load (kW)",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "scatter-limit": pw.scatter(
            apparent_power(),
            "active",
            "reactive",
            limit=130.0,
            xlabel="Active power (kW)",
            ylabel="Reactive power (kvar)",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "scatter-ellipse": pw.scatter(
            paired_errors(),
            "feeder_a",
            "feeder_b",
            by="season",
            ellipse=0.95,
            xlabel="Error of feeder A (kW)",
            ylabel="Error of feeder B (kW)",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "contour": pw.contour(
            score_surface(),
            "forecast",
            "reference",
            "score",
            mark="min",
            mark_label="Lowest score",
            xlabel="Dispersion of the forecast",
            ylabel="Dispersion of the reference",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "value-curves": pw.value_curves(
            value_by_ratio(), "ratio", "value", by="model", xlabel="Cost-loss ratio", backend=backend, size=GALLERY_SIZE
        ),
        "acf": pw.acf(
            hourly_load_autocorrelation(),
            "lag",
            "acf",
            band=1.96 / np.sqrt(24 * 60),
            window=(0, 24),
            retained=(24, 48, 72, 96),
            ticks=range(0, 169, 24),
            xlabel="Lag, hours",
            backend=backend,
            size=GALLERY_SIZE,
        ),
        "rank-lines": pw.rank_lines(
            window_ranks(), "window", "model", "rank", subject="CatBoost", backend=backend, size=GALLERY_SIZE
        ),
        "bar-rescaled": pw.bar(
            feeder_winkler(),
            "feeder",
            "rescaled",
            by="method",
            ylabel="Rescaled score, 1 is best",
            xlabel="",
            backend=backend,
            size=GALLERY_SIZE,
        ),
    }


def diagrams() -> dict[str, object]:
    """The block diagrams of the gallery, which are drawn with matplotlib on any engine setting.

    Returns:
        Diagram name to figure.
    """
    return {
        "flow": pw.flow(
            ["Smart meter readings", "Feature engineering", "Quantile regression forest", "Calibrated forecast"],
            highlight=2,
            icons=["speedometer2", "sliders", "diagram-3", "graph-up-arrow"],
            links=["clean", "fit", "calibrate"],
            title="Probabilistic forecasting pipeline",
            subtitle="From meter readings to calibrated quantiles",
        ),
        "stack": pw.stack(
            ["Application", "Library", "Engine", "Hardware"],
            highlight=1,
            icons=["window", "box-seam", "gear", "cpu"],
            links=["calls", "draws", "runs on"],
            title="Layers",
            subtitle="What each part depends on",
            width=3.2,
        ),
        "procedure": pw.procedure(
            [
                Step("speedometer2", "Meter data", "Half-hourly readings of each feeder."),
                Step("sliders", "Features", "Lags and calendar terms."),
                Step("diagram-3", "Model", "Quantile regression forest."),
                Step("graph-up-arrow", "Forecast", "Quantiles for each horizon."),
            ],
            groups=[("Training", 0, 2)],
            title="Forecasting procedure",
        ),
        "flowchart": pw.flowchart(
            [
                Stage("Data", "database", "work", "Collect data", "Smart meter readings"),
                Stage("Check", "shield-check", "check", "Check the fit", "Coverage on the held-out week"),
                Stage("Result", "bullseye", "result", "Use the forecast", "Dispatch decision"),
            ],
            exits={1: ("Refit", "the model")},
            branches=True,
            width=6.0,
        ),
        "contrast": pw.contrast(
            flow_layout(["Context", "Quantile"], width=3.0),
            flow_layout(["Context", "Levels", "Quantile"], width=4.8),
            headings=("Fixed levels", "Learned levels"),
            verdicts=("Same levels everywhere", "Levels set by the context"),
            gap=0.3,
        ),
        "lanes": pw.lanes(
            [
                Lane(
                    "Water allocation",
                    "droplet-fill",
                    "Set by habit, without a forecast.",
                    "Set by a seasonal outlook.",
                    "Water user association",
                ),
                Lane(
                    "Access to credit",
                    "cash-coin",
                    "Few households obtain a loan.",
                    "A documented production history.",
                    "Household",
                    "highlight",
                ),
            ],
            headings=("Today", "What the work changes", "Who takes the decision"),
            conditions_title="What must be in place",
            conditions=["Shared gauge records", "District recognition", "Data protection registration"],
        ),
        "timeline": pw.timeline(
            [Bar("Data foundation", 0, 3, (3, 16)), Bar("Water", 2, 15), Bar("Establishment", 1, 11)],
            [
                Milestone(3.6, "Drying model calibrated"),
                Milestone(8.0, "Water schedule recovered"),
                Milestone(15.6, "Handover"),
            ],
        ),
        "nested": pw.nested(
            ["Artificial intelligence", "Machine learning", "Deep learning"],
            overlap=("Data science", "Extracts value from data"),
            width=5.0,
        ),
        "overlap": pw.overlap(
            ["Detector A", "Detector B"],
            {("Detector A",): 21, ("Detector B",): 14, ("Detector A", "Detector B"): 8},
            width=3.4,
        ),
        "routes": pw.routes(
            ["Meter history", "Calendar"],
            "Shared model",
            ["Point forecast", "Interval"],
            source_links=["lags", "known"],
            width=5.6,
        ),
        "checklist": pw.checklist(["Volt-Watt", "Storage", "No action"], [False, True, True], width=2.6),
        "gauge": pw.gauge(1.06, limit=1.10, span=(1.0, 1.14), band=(1.03, 1.08), label="1.06 per unit"),
    }


ENGINE_TITLES = {"letsplot": "lets-plot", "plotnine": "plotnine", "matplotlib": "matplotlib"}
#: For each gallery chart, the question group it is shown under and the page section that teaches it.
CATALOGUE: dict[str, tuple[str, str]] = {
    "line": ("Time series", "charts/time-series.html#the-line-chart"),
    "line-labelled": ("Time series", "charts/time-series.html#many-lines-of-one-meaning"),
    "line-annotated": ("Time series", "charts/time-series.html#a-window-a-note-and-a-level"),
    "fan": ("Time series", "charts/time-series.html#the-fan-chart"),
    "acf": ("Time series", "charts/time-series.html#the-autocorrelation-chart"),
    "bar": ("Comparisons", "charts/comparisons.html#bars-grouped-and-with-an-interval"),
    "bar-rescaled": ("Comparisons", "examples/bars.html#scores-across-datasets"),
    "dumbbell": ("Comparisons", "charts/comparisons.html#best-and-worst-day"),
    "forest": ("Comparisons", "charts/comparisons.html#effects-with-their-intervals"),
    "intervals": ("Comparisons", "examples/bars.html#two-methods-within-each-category"),
    "ranking": ("Comparisons", "examples/bars.html#a-ranking-against-the-full-scale"),
    "waterfall": ("Comparisons", "examples/bars.html#where-a-difference-comes-from"),
    "significance": ("Comparisons", "charts/comparisons.html#which-methods-differ"),
    "rank-lines": ("Comparisons", "charts/comparisons.html#rank-lines"),
    "value-curves": ("Comparisons", "charts/comparisons.html#value-against-the-cost-loss-ratio"),
    "heatmap": ("Matrices and scatters", "charts/comparisons.html#heatmaps-and-their-scales"),
    "heatmap-diverging": ("Matrices and scatters", "charts/comparisons.html#heatmaps-and-their-scales"),
    "heatmap-correlation-winter": ("Matrices and scatters", "charts/comparisons.html#correlation-of-errors"),
    "heatmap-correlation-summer": ("Matrices and scatters", "charts/comparisons.html#correlation-of-errors"),
    "scatter": ("Matrices and scatters", "charts/comparisons.html#agreement-between-two-measures"),
    "scatter-limit": ("Matrices and scatters", "charts/comparisons.html#a-limit-on-a-scatter"),
    "scatter-ellipse": ("Matrices and scatters", "charts/comparisons.html#a-covariance-ellipse-on-a-scatter"),
    "contour": ("Matrices and scatters", "charts/comparisons.html#a-surface-over-two-settings"),
    "strip": ("Distributions", "charts/distributions.html#strip"),
    "raincloud": ("Distributions", "charts/distributions.html#raincloud"),
    "ridgeline": ("Distributions", "charts/distributions.html#ridgeline-across-levels"),
    "density": ("Distributions", "charts/distributions.html#density-on-two-kinds-of-day"),
    "histogram": ("Distributions", "charts/distributions.html#histogram"),
    "reliability": ("Calibration and backtests", "charts/calibration.html#reliability"),
    "coverage-width": ("Calibration and backtests", "charts/calibration.html#coverage-against-width"),
    "folds": ("Calibration and backtests", "charts/backtests.html#the-folds"),
}


def gallery_tabs(names: list[str]) -> str:
    """The reStructuredText of the gallery tabs: one tab for each engine, listing every chart under its question.

    The page is generated from the charts that are drawn, so a chart added to the gallery appears on the page
    without a line being written by hand. Each figure links to the section of the documentation that teaches it.

    Args:
        names: The chart names, in the order they are shown.

    Returns:
        The text of a ``tab-set`` directive.

    Raises:
        KeyError: If a chart has no entry in ``CATALOGUE``, so that no chart is added without a page to link to.
    """
    groups = list(dict.fromkeys(CATALOGUE[name][0] for name in names))
    lines = [".. tab-set::", "   :class: pw-gallery", ""]
    for backend in BACKENDS:
        lines += [f"   .. tab-item:: {ENGINE_TITLES[backend]}", ""]
        for group in groups:
            lines += [f"      .. rubric:: {group}", ""]
            for name in (name for name in names if CATALOGUE[name][0] == group):
                lines += [
                    f"      .. image:: _static/gallery/{name}-{backend}.svg",
                    f"         :target: {CATALOGUE[name][1]}",
                    f"         :alt: The {name.replace('-', ' ')} chart drawn with {ENGINE_TITLES[backend]}",
                    "",
                ]
    return "\n".join(lines)


def write_gallery_tabs(source: Path) -> None:
    """Write the include file of the gallery page, listing every chart on every engine.

    Args:
        source: The documentation source folder, where ``gallery.rst`` includes ``_gallery_tabs.inc`` from.
    """
    (source / "_gallery_tabs.inc").write_text(gallery_tabs(list(charts(BACKENDS[0]))), encoding="utf-8")


def write_gallery(target: Path) -> None:
    """Write one SVG for each chart and engine, and one for each diagram.

    Args:
        target: The folder to write into, created when missing.
    """
    target.mkdir(parents=True, exist_ok=True)
    alts = alt_texts(Path(__file__).parent)
    for backend in BACKENDS:
        for name, figure in charts(backend).items():
            pw.save(figure, target / f"{name}-{backend}.svg", alt=alt_for(f"{name}-{backend}", alts))
    for name, figure in diagrams().items():
        pw.save(figure, target / f"{name}.svg", alt=alt_for(name, alts))
