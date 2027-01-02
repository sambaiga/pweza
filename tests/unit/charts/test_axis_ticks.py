"""The tick options xticks and yticks of the line, the fan and the autocorrelation chart."""

from typing import Any

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.axes import AxisLimits, with_ticks

ENGINES = ["letsplot", "plotnine", "matplotlib"]
DAY = pd.DataFrame({"hour": np.arange(0.0, 24.0), "load": 30 + 10 * np.sin(np.arange(24) / 24 * 2 * np.pi)})
BAND = DAY.assign(low=DAY["load"] - 3, high=DAY["load"] + 3)
LAGS = pd.DataFrame({"lag": np.arange(0, 10), "acf": 0.8 ** np.arange(10)})


def test_ticks_asked_for_replace_the_chosen_ones_and_widen_the_limits_to_hold_them():
    widened = with_ticks(AxisLimits(0.0, 60.0, (0.0, 20.0, 40.0, 60.0)), [0, 25, 50, 75])
    assert widened == AxisLimits(0.0, 75.0, (0.0, 25.0, 50.0, 75.0))
    below = with_ticks(AxisLimits(10.0, 20.0, (10.0, 20.0)), [5, 15])
    assert (below.bottom, below.top) == (5.0, 20.0)


def test_no_ticks_asked_for_keeps_the_limits_and_an_empty_list_is_refused():
    chosen = AxisLimits(0.0, 1.0, (0.0, 1.0))
    assert with_ticks(chosen, None) is chosen
    with pytest.raises(ValueError, match="at least one position"):
        with_ticks(chosen, [])


def test_the_line_takes_vertical_ticks_on_the_matplotlib_engine():
    figure = pw.line(DAY, "hour", "load", yticks=[0, 25, 50], xticks=[0, 12, 24], backend="matplotlib")
    axes = figure.axes[0]
    assert list(axes.get_yticks()) == [0.0, 25.0, 50.0]
    assert list(axes.get_xticks()) == [0.0, 12.0, 24.0]
    assert axes.get_ylim()[0] <= 0.0 and axes.get_ylim()[1] >= 50.0


def test_the_line_takes_vertical_ticks_on_the_grammar_engines():
    specification = pw.line(DAY, "hour", "load", yticks=[0, 25, 50], backend="letsplot").as_dict()
    assert "[0.0, 25.0, 50.0]" in str(specification)


def test_the_fan_takes_vertical_and_horizontal_ticks():
    figure = pw.fan(
        BAND, "hour", "load", bands=[("low", "high")], xticks=range(0, 25, 6), yticks=[0, 20, 40], backend="matplotlib"
    )
    axes = figure.axes[0]
    assert list(axes.get_yticks()) == [0.0, 20.0, 40.0]
    assert list(axes.get_xticks()) == [0.0, 6.0, 12.0, 18.0, 24.0]


def test_the_autocorrelation_takes_vertical_and_horizontal_ticks():
    figure = pw.acf(LAGS, "lag", "acf", xticks=[0, 5, 9], yticks=[-0.5, 0.0, 1.0], backend="matplotlib")
    axes = figure.axes[0]
    assert list(axes.get_xticks()) == [0.0, 5.0, 9.0]
    assert list(axes.get_yticks()) == [-0.5, 0.0, 1.0]


@pytest.mark.parametrize("engine", ENGINES)
def test_every_engine_draws_the_line_with_chosen_ticks(engine, tmp_path):
    figure = pw.line(DAY, "hour", "load", xticks="hours", yticks=[20, 40], backend=engine)
    pw.save(figure, tmp_path / "ticks.png")
    assert (tmp_path / "ticks.png").stat().st_size > 2000


def test_the_old_name_of_the_horizontal_option_is_gone():
    old: dict[str, Any] = {"ticks": [0, 12]}
    with pytest.raises(TypeError, match="ticks"):
        pw.line(DAY, "hour", "load", backend="matplotlib", **old)
