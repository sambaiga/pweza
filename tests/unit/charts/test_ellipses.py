"""Tests of the covariance ellipse and of its use on a scatter chart."""

import _gallery
import numpy as np
import pytest

import pweza as pw
from pweza.charts.ellipses import covariance_ellipse

pytestmark = pytest.mark.unit


def sample(correlation: float, count: int = 4000) -> tuple[np.ndarray, np.ndarray]:
    generator = np.random.default_rng(5)
    values = generator.multivariate_normal(
        [2.0, -1.0], [[4.0, 2.0 * correlation * 3], [2.0 * correlation * 3, 9.0]], count
    )
    return values[:, 0], values[:, 1]


def inside_share(x_values: np.ndarray, y_values: np.ndarray, level: float) -> float:
    """The share of points inside the ellipse, by the Mahalanobis distance."""
    centre = np.array([x_values.mean(), y_values.mean()])
    inverse = np.linalg.inv(np.cov(np.vstack([x_values, y_values])))
    offsets = np.vstack([x_values, y_values]).T - centre
    distance = np.einsum("ij,jk,ik->i", offsets, inverse, offsets)
    return float((distance <= -2.0 * np.log1p(-level)).mean())


@pytest.mark.parametrize("level", [0.5, 0.9, 0.95])
def test_the_ellipse_holds_the_chosen_share_of_a_normal_sample(level):
    x_values, y_values = sample(0.6)
    assert inside_share(x_values, y_values, level) == pytest.approx(level, abs=0.02)


def test_the_outline_is_centred_on_the_mean_and_closed():
    x_values, y_values = sample(0.6)
    outline = covariance_ellipse(x_values, y_values, 0.95)
    assert outline["x"].iloc[0] == pytest.approx(outline["x"].iloc[-1])
    assert outline["x"].iloc[:-1].mean() == pytest.approx(x_values.mean(), abs=0.05)
    assert outline["y"].iloc[:-1].mean() == pytest.approx(y_values.mean(), abs=0.05)


def test_a_positive_correlation_tilts_the_outline_upwards():
    outline = covariance_ellipse(*sample(0.8), 0.95)
    assert np.corrcoef(outline["x"], outline["y"])[0, 1] > 0.5


def test_too_few_points_or_points_on_a_line_have_no_outline():
    assert covariance_ellipse(np.array([1.0, 2.0]), np.array([1.0, 2.0])).empty
    line = np.arange(10.0)
    assert covariance_ellipse(line, 2.0 * line + 1.0).empty


@pytest.mark.parametrize("level", [0.0, 1.0, -0.2, 1.5])
def test_a_level_outside_zero_and_one_is_refused(level):
    with pytest.raises(ValueError, match="level"):
        covariance_ellipse(np.arange(5.0), np.arange(5.0) ** 2, level)


def test_a_scatter_draws_one_outline_for_each_group_and_holds_it_in_the_axes():
    frame = _gallery.paired_errors()
    axes = pw.scatter(frame, "feeder_a", "feeder_b", by="season", ellipse=0.95, backend="matplotlib").axes[0]
    assert len(axes.lines) == 2
    for line in axes.lines:
        assert min(line.get_xdata()) >= axes.get_xlim()[0]
        assert max(line.get_xdata()) <= axes.get_xlim()[1]
        assert max(line.get_ydata()) <= axes.get_ylim()[1]


def test_a_scatter_without_an_ellipse_draws_no_outline():
    frame = _gallery.paired_errors()
    assert not pw.scatter(frame, "feeder_a", "feeder_b", by="season", backend="matplotlib").axes[0].lines


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_an_ellipse_draws_on_every_engine(backend):
    frame = _gallery.paired_errors()
    assert pw.scatter(frame, "feeder_a", "feeder_b", by="season", ellipse=0.9, backend=backend) is not None


def test_an_ellipse_outside_zero_and_one_is_refused_by_the_scatter():
    with pytest.raises(ValueError, match="ellipse"):
        pw.scatter(_gallery.paired_errors(), "feeder_a", "feeder_b", ellipse=1.0)
