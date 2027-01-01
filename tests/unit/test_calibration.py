"""Tests of the pure computation behind the calibration charts."""

import numpy as np
import pytest

from pweza.calibration import binomial_band, ecdf_difference, simultaneous_band

pytestmark = pytest.mark.unit


def test_the_binomial_band_is_centred_on_the_nominal_level_and_narrows_with_more_outcomes():
    lower, upper = binomial_band(0.9, [100, 10000])
    assert (lower < 0.9).all() and (upper > 0.9).all()
    assert (upper[1] - lower[1]) < (upper[0] - lower[0])
    assert upper[0] - lower[0] == pytest.approx(2 * 1.959963984540054 * np.sqrt(0.9 * 0.1 / 100))


def test_the_binomial_band_is_kept_inside_the_unit_interval():
    lower, upper = binomial_band(0.99, [5])
    assert upper[0] == 1.0 and 0.0 <= lower[0] < 0.99


@pytest.mark.parametrize("nominal", [0.0, 1.0, 1.5])
def test_a_nominal_level_outside_the_open_unit_interval_is_refused(nominal):
    with pytest.raises(ValueError, match="strictly between"):
        binomial_band(nominal, [10])


def test_a_count_that_is_not_positive_is_refused():
    with pytest.raises(ValueError, match="positive"):
        binomial_band(0.9, [10, 0])


def test_the_ecdf_difference_of_an_evenly_spaced_sample_is_zero_at_its_midpoints():
    values = (np.arange(10) + 0.5) / 10
    assert ecdf_difference(values, np.arange(11) / 10) == pytest.approx(np.zeros(11), abs=1e-12)


def test_a_sample_bunched_in_the_middle_has_a_negative_then_positive_difference():
    difference = ecdf_difference(np.full(50, 0.5), [0.25, 0.75])
    assert difference[0] == pytest.approx(-0.25) and difference[1] == pytest.approx(0.25)


@pytest.mark.parametrize("values", [[], [-0.1, 0.5], [0.5, 1.2]])
def test_values_outside_the_unit_interval_or_missing_are_refused(values):
    with pytest.raises(ValueError):
        ecdf_difference(values, [0.5])


def test_a_uniform_sample_stays_inside_the_simultaneous_band_about_as_often_as_the_level_says():
    grid = np.linspace(0.02, 0.98, 25)
    lower, upper = simultaneous_band(100, grid, level=0.9, simulations=1000)
    generator = np.random.default_rng(123)
    trials = np.array(
        [
            ((curve >= lower) & (curve <= upper)).all()
            for curve in (ecdf_difference(generator.random(100), grid) for _ in range(400))
        ]
    )
    assert trials.mean() == pytest.approx(0.9, abs=0.06)


def test_the_simultaneous_band_is_wider_than_the_pointwise_band_and_repeatable():
    grid = np.linspace(0.05, 0.95, 19)
    first = simultaneous_band(200, grid, simulations=800, seed=1)
    second = simultaneous_band(200, grid, simulations=800, seed=1)
    assert np.array_equal(first[0], second[0]) and np.array_equal(first[1], second[1])
    pointwise = np.sqrt(grid * (1 - grid) / 200) * 1.96
    assert (first[1] >= pointwise * 0.9).all()


@pytest.mark.parametrize(("size", "level"), [(0, 0.9), (10, 0.0), (10, 1.0)])
def test_a_band_for_an_impossible_sample_or_level_is_refused(size, level):
    with pytest.raises(ValueError):
        simultaneous_band(size, [0.5], level=level)
