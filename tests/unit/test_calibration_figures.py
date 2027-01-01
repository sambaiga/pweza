"""Tests of the calibration example: the data carry what the page says, and each figure is drawn."""

import _calibration_figures
import pytest

pytestmark = pytest.mark.unit


def test_every_figure_of_the_calibration_page_is_drawn():
    assert set(_calibration_figures.calibration_figures()) == {
        "calibration-pit",
        "calibration-histogram",
        "calibration-coverage",
        "calibration-reliability",
    }


def test_the_outlook_covers_less_than_the_posterior_at_every_lead():
    frame = _calibration_figures.interval_coverage().pivot(index="lead", columns="forecast", values="coverage")
    assert (frame["Posterior"] > frame["Seasonal outlook"]).all()
    assert frame["Posterior"].between(0.7, 0.9).all()


def test_the_raw_probabilities_are_too_extreme_and_the_recalibrated_ones_are_not():
    frame = _calibration_figures.onset_reliability()
    raw = frame[frame["forecast"] == "Raw"].set_index("level")["observed"]
    recalibrated = frame[frame["forecast"] == "Recalibrated"].set_index("level")["observed"]
    assert raw[0.9] == pytest.approx(0.72, abs=0.005)
    assert raw.iloc[0] == pytest.approx(0.28, abs=0.005)
    assert (recalibrated.index.to_series() - recalibrated).abs().max() < 0.02


def test_climatology_pit_values_are_too_high_and_the_outlook_gathers_at_the_ends():
    pit = _calibration_figures.onset_pit()
    by = {name: group["pit"] for name, group in pit.groupby("forecast")}
    assert by["Climatology"].mean() > 0.55
    assert ((by["Seasonal outlook"] < 0.1) | (by["Seasonal outlook"] > 0.9)).mean() > 0.4
    assert ((by["Posterior"] < 0.1) | (by["Posterior"] > 0.9)).mean() < 0.3
