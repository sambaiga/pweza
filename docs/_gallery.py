"""The gallery of the documentation: every chart on every engine, drawn from small synthetic data of a feeder."""

from pathlib import Path

from _forecast_figures import forecast_day, level_errors
from _study_figures import effects, fold_windows, reliability_curves
import numpy as np
import pandas as pd

import pweza as pw
from pweza.diagrams import Bar, Lane, Milestone, Stage, Step
from pweza.diagrams.arrange import flow_layout

BACKENDS = ("letsplot", "plotnine", "matplotlib")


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
            title="Forecast and 90 % interval",
            ylabel="Net load (kW)",
            backend=backend,
        ),
        "line-labelled": pw.line(
            feeder_day(),
            "hour",
            "load",
            by="series",
            label_ends=True,
            legend=False,
            title="Lines named at their ends",
            ylabel="Net load (kW)",
            backend=backend,
        ),
        "bar": pw.bar(
            model_scores(),
            "model",
            "nrmse",
            by="feeder",
            title="Error falls from persistence to the neural model",
            ylabel="NRMSE",
            backend=backend,
        ),
        "heatmap": pw.heatmap(
            skill_matrix(),
            "horizon",
            "model",
            "skill",
            title="Skill over persistence grows with the horizon",
            xlabel="Forecast horizon",
            ylabel="",
            backend=backend,
        ),
        "heatmap-diverging": pw.heatmap(
            skill_change(),
            "horizon",
            "model",
            "change",
            scale="diverging",
            title="Change in skill against the linear model",
            xlabel="Forecast horizon",
            ylabel="",
            backend=backend,
        ),
        "dumbbell": pw.dumbbell(
            feeder_crps(),
            "feeder",
            "persistence",
            "method",
            title="The method lowers CRPS on three of four feeders",
            xlabel="CRPS (kW)",
            backend=backend,
        ),
        "strip": pw.strip(
            fold_errors(),
            "model",
            "nrmse",
            title="Fold errors shrink and tighten with the model",
            ylabel="NRMSE per fold",
            xlabel="",
            backend=backend,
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
        ),
        "ridgeline": pw.ridgeline(
            level_errors(), "error", "level", band=(-0.5, 0.5), xlabel="Forecast error (kW)", backend=backend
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
        ),
        "reliability": pw.reliability(
            reliability_curves(), "level", "observed", by="forecast", xlabel="Nominal quantile level", backend=backend
        ),
        "folds": pw.folds(fold_windows(), "fold", "part", "start", "end", backend=backend),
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
        "gauge": pw.gauge(1.06, limit=1.10, span=(1.0, 1.14), band=(1.03, 1.08), label="1.06 per unit"),
    }


def write_gallery(target: Path) -> None:
    """Write one SVG for each chart and engine, and one for each diagram.

    Args:
        target: The folder to write into, created when missing.
    """
    target.mkdir(parents=True, exist_ok=True)
    for backend in BACKENDS:
        for name, figure in charts(backend).items():
            pw.save(figure, target / f"{name}-{backend}.svg")
    for name, figure in diagrams().items():
        pw.save(figure, target / f"{name}.svg")
