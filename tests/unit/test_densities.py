import numpy as np
import pytest

from pweza.densities import density_grid, gaussian_density, silverman_bandwidth


def sample() -> np.ndarray:
    return np.random.default_rng(0).normal(5.0, 2.0, 600)


def test_the_density_integrates_to_one_and_peaks_near_the_mean_of_a_normal_sample():
    grid = density_grid(sample())
    curve = gaussian_density(sample(), grid)
    assert np.trapezoid(curve, grid) == pytest.approx(1.0, abs=0.01)
    assert grid[curve.argmax()] == pytest.approx(5.0, abs=0.7)


def test_the_grid_covers_the_sample_and_reaches_beyond_it_by_three_bandwidths():
    grid = density_grid([0.0, 1.0, 2.0], bandwidth=0.5)
    assert grid[0] == pytest.approx(-1.5) and grid[-1] == pytest.approx(3.5) and len(grid) == 256


def test_the_rule_of_thumb_bandwidth_shrinks_as_the_sample_grows():
    data = np.random.default_rng(1).normal(size=4000)
    assert silverman_bandwidth(data[:100]) > silverman_bandwidth(data)


def test_a_constant_sample_still_has_a_positive_bandwidth_and_missing_values_are_ignored():
    assert silverman_bandwidth([2.0, 2.0, 2.0, np.nan]) > 0


def test_a_sample_in_chunks_gives_the_same_curve_as_the_direct_sum():
    data = np.random.default_rng(2).normal(size=1500)  # longer than one chunk of 512
    grid = np.linspace(-4, 4, 50)
    direct = np.exp(-0.5 * ((grid[:, None] - data[None, :]) / 0.3) ** 2).sum(axis=1) / (
        data.size * 0.3 * np.sqrt(2 * np.pi)
    )
    assert gaussian_density(data, grid, 0.3) == pytest.approx(direct, rel=1e-10)


def test_too_few_values_and_a_non_positive_bandwidth_are_refused():
    with pytest.raises(ValueError, match="at least two"):
        silverman_bandwidth([1.0])
    with pytest.raises(ValueError, match="must be positive"):
        gaussian_density([1.0, 2.0, 3.0], [0.0, 1.0], bandwidth=0.0)
