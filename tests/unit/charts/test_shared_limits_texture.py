"""Tests of limits shared between figures and of the hatch texture of grouped bars."""

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.errors import UnsupportedFeatureError

pytestmark = pytest.mark.unit

QUIET = pd.DataFrame({"hour": range(10), "load": np.linspace(1.0, 3.0, 10)})
BUSY = pd.DataFrame({"hour": range(10), "load": np.linspace(2.0, 9.0, 10)})


def test_shared_limits_hold_the_values_of_every_figure():
    limits = pw.shared_limits(QUIET["load"], BUSY["load"])
    assert limits.bottom <= 1.0 and limits.top >= 9.0


def test_shared_limits_can_start_at_zero_or_cover_a_rate():
    assert pw.shared_limits([4.0, 9.0], from_zero=True).bottom == 0.0
    assert (
        pw.shared_limits([0.2, 0.4], unit_interval=True).bottom,
        pw.shared_limits([0.2], unit_interval=True).top,
    ) == (
        0.0,
        1.0,
    )


def test_two_line_figures_given_shared_limits_draw_the_same_vertical_axis():
    limits = pw.shared_limits(QUIET["load"], BUSY["load"])
    axes = [
        pw.line(frame, "hour", "load", limits=limits, backend="matplotlib").axes[0].get_ylim()
        for frame in (QUIET, BUSY)
    ]
    assert axes[0] == axes[1] == (limits.bottom, limits.top)


def test_without_shared_limits_the_two_figures_differ():
    own = [pw.line(frame, "hour", "load", backend="matplotlib").axes[0].get_ylim() for frame in (QUIET, BUSY)]
    assert own[0] != own[1]


def test_a_fan_takes_shared_limits_too():
    frame = pd.DataFrame({"hour": range(5), "median": [1.0] * 5, "low": [0.5] * 5, "high": [1.5] * 5})
    limits = pw.shared_limits([0.0, 20.0])
    figure = pw.fan(frame, "hour", "median", bands=[("low", "high")], limits=limits, backend="matplotlib")
    assert figure.axes[0].get_ylim() == (limits.bottom, limits.top)


GROUPED = pd.DataFrame({"model": list("abab"), "group": ["x", "x", "y", "y"], "value": [3.0, 2.0, 2.0, 3.0]})


def test_a_texture_gives_each_group_its_own_hatch():
    figure = pw.bar(GROUPED, "model", "value", by="group", texture=True, backend="matplotlib")
    hatches = {container.patches[0].get_hatch() for container in figure.axes[0].containers}
    assert len(hatches) == 2 and None not in hatches


def test_without_a_texture_the_bars_are_plain():
    figure = pw.bar(GROUPED, "model", "value", by="group", backend="matplotlib")
    assert {container.patches[0].get_hatch() for container in figure.axes[0].containers} == {None}


def test_a_texture_needs_groups():
    with pytest.raises(UnsupportedFeatureError, match="give by"):
        pw.bar(GROUPED, "model", "value", texture=True, backend="matplotlib")


@pytest.mark.parametrize("backend", ["letsplot", "plotnine"])
def test_a_texture_is_refused_on_the_grammar_engines(backend):
    with pytest.raises(UnsupportedFeatureError, match="matplotlib"):
        pw.bar(GROUPED, "model", "value", by="group", texture=True, backend=backend)
