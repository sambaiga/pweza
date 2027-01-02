"""Tests of the staircase data."""

import pandas as pd
import pytest

from pweza.charts.steps import stepped
from pweza.errors import UnknownChoiceError

pytestmark = pytest.mark.unit

POINTS = pd.DataFrame({"x": [2, 0, 1], "y": [7, 5, 6]})


def test_a_post_step_holds_each_value_forward_to_the_next_breakpoint():
    corners = stepped(POINTS, "x")
    assert corners[["x", "y"]].to_numpy().tolist() == [[0, 5], [1, 5], [1, 6], [2, 6], [2, 7]]


def test_a_pre_step_holds_each_value_back_to_the_previous_breakpoint():
    corners = stepped(POINTS, "x", where="pre")
    assert corners[["x", "y"]].to_numpy().tolist() == [[0, 5], [0, 6], [1, 6], [1, 7], [2, 7]]


def test_every_column_is_carried_so_a_band_steps_with_its_line():
    frame = POINTS.assign(low=POINTS["y"] - 1, high=POINTS["y"] + 1)
    corners = stepped(frame, "x")
    assert ((corners["high"] - corners["low"]) == 2).all()
    assert (corners["y"] - corners["low"] == 1).all()


def test_each_group_is_stepped_on_its_own_in_order_of_first_appearance():
    frame = pd.DataFrame({"x": [0, 1, 0, 1], "y": [1, 2, 3, 4], "by": ["b", "b", "a", "a"]})
    corners = stepped(frame, "x", by="by")
    assert corners["by"].tolist() == ["b", "b", "b", "a", "a", "a"]
    assert corners["y"].tolist() == [1, 1, 2, 3, 3, 4]


def test_a_single_point_stays_a_single_corner():
    assert len(stepped(POINTS.head(1), "x")) == 1


def test_an_unknown_rule_is_refused_with_the_valid_ones():
    with pytest.raises(UnknownChoiceError, match="post, pre"):
        stepped(POINTS, "x", where="mid")
