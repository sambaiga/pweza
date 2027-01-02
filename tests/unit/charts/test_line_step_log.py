"""Tests of the staircase and logarithmic options of the line chart."""

import pandas as pd
import pytest

import pweza as pw
from pweza.errors import UnknownChoiceError, UnsupportedFeatureError

pytestmark = pytest.mark.unit

TAIL = pd.DataFrame({"error": [1.0, 2.0, 3.0, 4.0], "probability": [0.5, 0.2, 0.05, 0.01]})


def test_a_logarithmic_axis_is_drawn_with_a_tick_at_every_power_of_ten():
    figure = pw.line(TAIL, "error", "probability", log=True, backend="matplotlib")
    axes = figure.axes[0]
    assert axes.get_yscale() == "log"
    assert axes.get_ylim() == (0.01, 1.0)
    assert list(axes.get_yticks()) == [0.01, 0.1, 1.0]


def test_a_reference_line_on_a_logarithmic_axis_widens_the_limits_to_hold_it():
    figure = pw.line(TAIL, "error", "probability", log=True, reference=0.001, backend="matplotlib")
    assert figure.axes[0].get_ylim()[0] == 0.001


def test_the_logarithmic_axis_draws_on_every_engine(backend):
    assert pw.line(TAIL, "error", "probability", log=True, backend=backend) is not None


def test_a_value_that_is_not_above_zero_is_refused_on_a_logarithmic_axis():
    with pytest.raises(ValueError, match="above zero"):
        pw.line(TAIL.assign(probability=[0.5, 0.2, 0.05, 0.0]), "error", "probability", log=True)


@pytest.mark.parametrize("option", [{"from_zero": True}, {"unit_interval": True}])
def test_a_logarithmic_axis_has_no_zero_or_unit_interval(option):
    with pytest.raises(UnsupportedFeatureError, match="no zero"):
        pw.line(TAIL, "error", "probability", log=True, **option)


def test_end_labels_are_not_offered_on_a_logarithmic_axis():
    frame = TAIL.assign(model=["a"] * 4)
    with pytest.raises(UnsupportedFeatureError, match="logarithmic"):
        pw.line(frame, "error", "probability", by="model", label_ends=True, log=True)


def test_a_staircase_draws_the_corners_of_the_steps():
    figure = pw.line(TAIL, "error", "probability", step="post", backend="matplotlib")
    line = figure.axes[0].lines[0]
    assert len(line.get_xdata()) == 2 * len(TAIL) - 1
    assert list(line.get_xdata())[:3] == [1.0, 2.0, 2.0]


def test_a_band_between_two_columns_follows_the_staircase(backend):
    frame = TAIL.assign(low=TAIL["probability"] * 0.5, high=TAIL["probability"] * 2)
    assert pw.line(frame, "error", "probability", lower="low", upper="high", step="pre", backend=backend) is not None


def test_a_staircase_refuses_markers_and_an_unknown_rule():
    with pytest.raises(UnsupportedFeatureError, match="no markers"):
        pw.line(TAIL, "error", "probability", step="post", markers=True)
    with pytest.raises(UnknownChoiceError):
        pw.line(TAIL, "error", "probability", step="mid")
