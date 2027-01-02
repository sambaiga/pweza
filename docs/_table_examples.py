"""The tables of the tables guide: a benchmark with the best values marked, skill by horizon and a dark preset."""

import pandas as pd

import pweza as pw

SOURCE = "Simulated scores of four day-ahead forecasters of one feeder."


def benchmark_scores() -> pd.DataFrame:
    """Simulated scores of four forecasters: two point errors, two probabilistic scores and the coverage.

    Returns:
        One row per model, with ``model``, ``nrmse`` and ``mae`` (point), ``crps`` and ``winkler`` (probabilistic)
        and ``coverage`` as a fraction of the observations inside the 90 % interval.
    """
    return pd.DataFrame(
        {
            "model": ["Persistence", "Seasonal naive", "Gradient boosting", "Neural quantile"],
            "nrmse": [12.1, 9.4, 6.8, 6.1],
            "mae": [4.21, 3.40, 2.71, 2.48],
            "crps": [3.02, 2.44, 1.91, 1.74],
            "winkler": [21.5, 17.2, 13.9, 12.6],
            "coverage": [0.71, 0.83, 0.88, 0.90],
        }
    )


def skill_by_horizon() -> pd.DataFrame:
    """Simulated skill against persistence, in the fraction of its error removed, at four horizons for two models.

    Returns:
        One row per horizon, with ``horizon`` and the columns ``boosting_nrmse``, ``boosting_crps``,
        ``neural_nrmse`` and ``neural_crps``.
    """
    return pd.DataFrame(
        {
            "horizon": ["1 hour", "6 hours", "24 hours", "48 hours"],
            "boosting_nrmse": [0.52, 0.47, 0.44, 0.38],
            "boosting_crps": [0.49, 0.44, 0.37, 0.31],
            "neural_nrmse": [0.55, 0.50, 0.49, 0.44],
            "neural_crps": [0.53, 0.49, 0.42, 0.40],
        }
    )


def benchmark_table(style: str | None = None):
    """The benchmark as a comparison with the best value of each score marked and the scores grouped.

    Args:
        style: A preset name; the current style when ``None``.

    Returns:
        The Great Tables object.
    """
    return pw.metrics(
        benchmark_scores(),
        lower_is_better=["nrmse", "mae", "crps", "winkler"],
        stub="model",
        spanners={"Point": ["nrmse", "mae"], "Probabilistic": ["crps", "winkler", "coverage"]},
        percentages=["coverage"],
        labels={
            "nrmse": "NRMSE, %",
            "mae": "MAE, kW",
            "crps": "CRPS, kW",
            "winkler": "Winkler",
            "coverage": "Coverage",
        },
        decimals=2,
        title="Day-ahead forecasts of one feeder",
        subtitle="The lowest error of each score is marked; coverage is best when it is close to the nominal 90 %",
        source=SOURCE,
        style=style,
    )


def horizon_table():
    """Skill by horizon as percentages, grouped by model.

    Returns:
        The Great Tables object.
    """
    return pw.table(
        skill_by_horizon(),
        stub="horizon",
        spanners={
            "Gradient boosting": ["boosting_nrmse", "boosting_crps"],
            "Neural quantile": ["neural_nrmse", "neural_crps"],
        },
        labels={
            "boosting_nrmse": "NRMSE",
            "boosting_crps": "CRPS",
            "neural_nrmse": "NRMSE",
            "neural_crps": "CRPS",
        },
        percentages=["boosting_nrmse", "boosting_crps", "neural_nrmse", "neural_crps"],
        title="Error removed against persistence",
        subtitle="Skill falls as the horizon grows, and the neural model keeps more of it",
        source=SOURCE,
    )


def table_examples() -> dict[str, str]:
    """The HTML of the tables of the tables guide.

    Returns:
        File name to HTML.
    """
    return {
        "table-benchmark.html": benchmark_table().as_raw_html(),
        "table-horizon.html": horizon_table().as_raw_html(),
        "table-benchmark-night.html": benchmark_table("night").as_raw_html(),
    }
