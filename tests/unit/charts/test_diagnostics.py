"""Tests of the calibration charts: coverage against its binomial band and the PIT ECDF difference."""

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.calibration import binomial_band
from pweza.errors import MissingColumnError, UnsupportedFeatureError

pytestmark = pytest.mark.unit


def coverage_frame() -> pd.DataFrame:
    hours = list(range(6))
    return pd.DataFrame(
        {
            "hour": hours * 2,
            "coverage": [0.88, 0.91, 0.79, 0.90, 0.93, 0.89] * 2,
            "n": [200, 200, 50, 200, 200, 200] * 2,
            "model": ["linear"] * 6 + ["neural"] * 6,
        }
    )


def test_coverage_draws_the_band_for_the_first_group_only_from_each_points_count():
    figure = pw.coverage(coverage_frame(), "hour", "coverage", "n", 0.9, by="model", backend="matplotlib")
    assert len(figure.axes[0].collections) == 1  # one band
    lower, upper = binomial_band(0.9, [200, 200, 50, 200, 200, 200])
    edges = figure.axes[0].collections[0].get_paths()[0].vertices
    assert edges[:, 1].min() == pytest.approx(lower.min()) and edges[:, 1].max() == pytest.approx(upper.max())


def test_coverage_marks_the_nominal_level_with_a_dotted_reference():
    figure = pw.coverage(coverage_frame(), "hour", "coverage", "n", 0.9, by="model", backend="matplotlib")
    assert any(line.get_ydata()[0] == 0.9 and line.get_linestyle() == ":" for line in figure.axes[0].lines)


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_coverage_draws_on_every_engine(backend, tmp_path):
    figure = pw.coverage(coverage_frame(), "hour", "coverage", "n", 0.9, by="model", backend=backend)
    assert pw.save(figure, tmp_path / "coverage.png").stat().st_size > 1000


def test_coverage_reports_a_missing_column_and_a_bad_nominal_level():
    with pytest.raises(MissingColumnError, match="'nope'"):
        pw.coverage(coverage_frame(), "hour", "nope", "n", 0.9, backend="matplotlib")
    with pytest.raises(ValueError, match="strictly between"):
        pw.coverage(coverage_frame(), "hour", "coverage", "n", 1.0, backend="matplotlib")


def pit_frame() -> pd.DataFrame:
    generator = np.random.default_rng(5)
    return pd.DataFrame(
        {
            "pit": np.concatenate([generator.random(300), generator.beta(4, 4, 300)]),
            "model": ["calibrated"] * 300 + ["too wide"] * 300,
        }
    )


def test_a_pit_chart_draws_one_curve_for_each_group_inside_one_band():
    figure = pw.pit_ecdf(pit_frame(), "pit", by="model", backend="matplotlib")
    axes = figure.axes[0]
    assert len(axes.collections) == 1
    curves = [line for line in axes.lines if len(line.get_xdata()) == 101]
    assert len(curves) == 2


def test_a_forecast_that_is_too_wide_leaves_the_band_and_a_calibrated_one_does_not():
    figure = pw.pit_ecdf(pit_frame(), "pit", by="model", backend="matplotlib")
    axes = figure.axes[0]
    edges = axes.collections[0].get_paths()[0].vertices
    upper = edges[:, 1].max()
    heights = sorted(float(np.abs(line.get_ydata()).max()) for line in axes.lines if len(line.get_xdata()) == 101)
    assert heights[0] <= upper and heights[1] > upper


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_a_pit_chart_draws_on_every_engine(backend, tmp_path):
    figure = pw.pit_ecdf(pit_frame(), "pit", by="model", backend=backend)
    assert pw.save(figure, tmp_path / "pit.png").stat().st_size > 1000


def test_a_pit_chart_without_groups_draws_one_curve():
    figure = pw.pit_ecdf(pit_frame().iloc[:300], "pit", backend="matplotlib")
    assert len([line for line in figure.axes[0].lines if len(line.get_xdata()) == 101]) == 1


def test_a_pit_chart_refuses_five_groups_and_values_outside_the_unit_interval():
    many = pd.DataFrame({"pit": np.linspace(0.05, 0.95, 50), "model": list("abcde") * 10})
    with pytest.raises(UnsupportedFeatureError, match="at most four"):
        pw.pit_ecdf(many, "pit", by="model", backend="matplotlib")
    with pytest.raises(ValueError, match="unit interval"):
        pw.pit_ecdf(pd.DataFrame({"pit": [0.2, 1.4]}), "pit", backend="matplotlib")
