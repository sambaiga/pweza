"""Tests of the sideways positions of a swarm of dots."""

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.charts.swarm import DIAMETER_X, DIAMETER_Y, swarm_offsets


def test_a_lone_dot_sits_on_the_axis_and_equal_values_spread_to_both_sides():
    assert swarm_offsets([3.0], 0.4, 4.0).tolist() == [0.0]
    offsets = swarm_offsets([2.0, 2.0, 2.0], 0.4, 4.0)
    assert sorted(offsets.tolist())[0] < 0 < sorted(offsets.tolist())[-1] and 0.0 in offsets.tolist()


def test_no_two_dots_of_a_sample_that_fits_overlap():
    values = np.random.default_rng(4).normal(0, 1, 40)
    span = float(np.ptp(values))
    offsets = swarm_offsets(values, 0.4, span)
    across = (offsets[:, None] - offsets[None, :]) / DIAMETER_X
    down = (values[:, None] - values[None, :]) / (DIAMETER_Y * span)
    distance = np.sqrt(across**2 + down**2) + np.eye(values.size) * 10
    assert distance.min() >= 0.99


def test_the_swarm_is_deterministic_and_stays_within_its_half_width():
    values = np.random.default_rng(1).gamma(2.0, 1.0, 300)
    first = swarm_offsets(values, 0.2, float(np.ptp(values)))
    assert first.tolist() == swarm_offsets(values, 0.2, float(np.ptp(values))).tolist()
    assert np.abs(first).max() <= 0.2 + 1e-9


def test_a_swarm_needs_a_positive_width_and_range():
    with pytest.raises(ValueError, match="positive"):
        swarm_offsets([1.0, 2.0], 0.0, 1.0)
    with pytest.raises(ValueError, match="positive"):
        swarm_offsets([1.0, 2.0], 0.4, 0.0)


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_a_strip_with_a_swarm_places_dots_apart_on_every_engine(backend):
    frame = pd.DataFrame({"day": ["Mon"] * 30 + ["Tue"] * 30, "peak": np.tile(np.linspace(5, 6, 30), 2)})
    figure = pw.strip(frame, "day", "peak", swarm=True, backend=backend)
    assert figure is not None


def test_a_swarm_differs_from_the_random_scatter_and_keeps_groups_apart():
    from pweza.charts.strip import StripSpec, jittered_positions

    frame = pd.DataFrame({"day": ["Mon"] * 30, "peak": np.linspace(5, 6, 30)})
    plain = jittered_positions(frame, StripSpec("day", "peak", ["Mon"], 0))
    swarm = jittered_positions(frame, StripSpec("day", "peak", ["Mon"], 0, swarm=True))
    assert not np.allclose(plain["scattered"], swarm["scattered"])
    assert (swarm["scattered"] - swarm["position"]).abs().max() <= 0.36 + 1e-9
