"""Tests of the sketch of a series and its forecasts."""

import matplotlib.figure
import numpy as np
import pytest

import pweza as pw
from pweza.diagrams.trajectories import END, ORIGIN, forecast_series, horizon_positions, series

pytestmark = pytest.mark.unit


def test_the_horizons_are_equally_spaced_and_end_at_the_last_one():
    steps = horizon_positions(4)
    assert steps[-1] == pytest.approx(END) and steps[0] > ORIGIN
    assert np.diff(steps) == pytest.approx(np.full(3, (END - ORIGIN) / 4))


def test_the_direct_forecast_stays_close_to_the_outcome_and_the_recursive_one_drifts():
    after = np.linspace(ORIGIN, END, 50)
    direct = np.abs(forecast_series(after, "direct") - series(after)).max()
    recursive = forecast_series(after, "recursive") - series(after)
    assert direct < 0.02 and recursive[-1] > 0.1
    assert np.all(np.diff(recursive) >= -1e-12)


def test_the_recursive_forecast_starts_at_the_outcome_at_the_origin():
    origin = np.array([ORIGIN])
    assert forecast_series(origin, "recursive")[0] == pytest.approx(series(origin)[0])


def figure_of(kind: str, horizons: int = 3) -> matplotlib.figure.Figure:
    figure = pw.strategy(kind, horizons=horizons, width=5.0)
    assert isinstance(figure, matplotlib.figure.Figure)
    return figure


def texts_of(figure: matplotlib.figure.Figure) -> set[str]:
    return {text.get_text().replace("\n", " ") for text in figure.axes[0].texts}


def test_the_direct_sketch_has_one_span_for_each_horizon_and_no_error_band():
    texts = texts_of(figure_of("direct", 4))
    assert {"Observed", "Forecast", "Outcome", "Every span starts at the origin"} <= texts
    assert "Error accumulates" not in texts


def test_the_recursive_sketch_names_the_accumulating_error_and_the_hops():
    texts = texts_of(figure_of("recursive"))
    assert {"Error accumulates", "Each hop starts from the previous forecast"} <= texts


def test_the_recursive_sketch_shades_the_gap_between_the_forecast_and_the_outcome():
    assert len(figure_of("recursive").axes[0].collections) == 1
    assert len(figure_of("direct").axes[0].collections) == 0
