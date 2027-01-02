"""Tests of the value axis, the tidy axes and the padded limits."""

import numpy as np
import pytest

import pweza as pw
from pweza import toolkit as tk
from pweza.axes import padded_limits

pytestmark = pytest.mark.unit


@pytest.fixture(autouse=True)
def clean_state():
    pw.reset()
    tk.use_file_backend()
    yield
    pw.reset()


@pytest.mark.parametrize(
    ("arrays", "expected"),
    [
        (([0.0, 10.0],), (-0.4, 10.4)),
        (([5.0, 5.0],), (4.8, 5.2)),
        (([],), None),
        (([1.0, np.nan],), None),
        (([0.0], [10.0]), (-0.4, 10.4)),
    ],
)
def test_limits_are_padded_by_a_share_of_the_range_of_every_array(arrays, expected):
    result = padded_limits(*arrays)
    assert result == pytest.approx(expected) if expected else result is None


def test_the_value_axis_gets_the_round_limits_and_ticks_of_the_charts():
    _, axes = tk.new_panel()
    limits = tk.set_value_axis(axes, [14.6, 71.4])
    assert limits is not None
    assert (limits.bottom, limits.top) == tuple(axes.get_ylim())
    assert list(axes.get_yticks()) == list(limits.ticks)
    _, wide = tk.new_panel()
    tk.set_value_axis(wide, [0.0, 3.0], horizontal=True, from_zero=True)
    assert wide.get_xlim()[0] == 0.0


def test_the_value_axis_is_left_alone_when_nothing_finite_is_shown():
    _, axes = tk.new_panel()
    before = axes.get_ylim()
    assert tk.set_value_axis(axes, [], [np.nan]) is None
    assert axes.get_ylim() == before


def test_tidy_keeps_the_left_and_bottom_lines_and_despine_hides_them_on_request():
    _, axes = tk.new_panel()
    tk.tidy(axes)
    assert not axes.spines["top"].get_visible() and not axes.spines["right"].get_visible()
    tk.despine(axes, left=True)
    assert not axes.spines["left"].get_visible() and axes.spines["bottom"].get_visible()
    tk.despine(axes, bottom=True)
    assert not axes.spines["bottom"].get_visible()
