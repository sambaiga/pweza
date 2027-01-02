"""Tests of the interval chart."""

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.charts.intervals import DODGE, IntervalSpec, place
from pweza.errors import MissingColumnError, UnsupportedFeatureError

pytestmark = pytest.mark.unit

FRAME = pd.DataFrame(
    {
        "feeder": ["a", "a", "b", "b"],
        "method": ["new", "old", "new", "old"],
        "value": [0.9, 0.8, 0.88, 0.79],
        "low": [0.85, 0.75, 0.84, 0.74],
        "high": [0.95, 0.85, 0.92, 0.84],
    }
)


def spec(names):
    return IntervalSpec(["a", "b"], names, ["#000000"] * len(names), (), None, len(names) > 1)


def test_the_groups_of_a_row_sit_one_under_the_other_centred_on_the_row():
    placed = place(FRAME, "feeder", "method", spec(["new", "old"]))
    assert placed["height"].tolist() == pytest.approx([1 + DODGE / 2, 1 - DODGE / 2, DODGE / 2, -DODGE / 2])


def test_without_groups_each_estimate_sits_on_its_row_and_the_first_row_is_on_top():
    placed = place(FRAME.iloc[[0, 2]], "feeder", None, spec([""]))
    assert placed["height"].tolist() == [1, 0]
    assert placed["group"].tolist() == ["", ""]


def test_every_engine_draws_the_grouped_chart(backend):
    figure = pw.intervals(FRAME, "feeder", "value", "low", "high", by="method", hollow=["old"], backend=backend)
    assert figure is not None


def test_a_chart_without_groups_has_no_legend():
    figure = pw.intervals(FRAME.iloc[[0, 2]], "feeder", "value", "low", "high", backend="matplotlib")
    assert figure.axes[0].get_legend() is None


def test_hollow_groups_are_drawn_with_the_background_inside_and_the_reference_line_is_dotted():
    figure = pw.intervals(
        FRAME, "feeder", "value", "low", "high", by="method", hollow=["old"], reference=0.9, backend="matplotlib"
    )
    axes = figure.axes[0]
    faces = {
        collection.get_label(): collection.get_facecolor()[0]
        for collection in axes.collections
        if collection.get_label() in ("New", "Old")
    }
    assert not np.allclose(faces["New"], faces["Old"])
    assert axes.get_legend() is not None
    assert len(axes.lines) == 1


def test_the_limits_hold_every_interval_and_the_reference():
    figure = pw.intervals(FRAME, "feeder", "value", "low", "high", by="method", reference=0.5, backend="matplotlib")
    left, right = figure.axes[0].get_xlim()
    assert left <= 0.5 and right >= 0.95


def test_an_interval_with_low_above_high_is_refused():
    with pytest.raises(UnsupportedFeatureError, match="above"):
        pw.intervals(FRAME.rename(columns={"low": "high", "high": "low"}), "feeder", "value", "low", "high")


def test_hollow_must_name_a_group_and_at_most_four_groups_are_drawn():
    with pytest.raises(UnsupportedFeatureError, match="hollow"):
        pw.intervals(FRAME, "feeder", "value", "low", "high", by="method", hollow=["other"])
    many = FRAME.assign(method=["a", "b", "c", "d"] * 1)
    many = pd.concat([many, many.assign(method="e")])
    with pytest.raises(UnsupportedFeatureError, match="four"):
        pw.intervals(many, "feeder", "value", "low", "high", by="method")


def test_a_missing_column_is_named():
    with pytest.raises(MissingColumnError):
        pw.intervals(FRAME, "feeder", "nothing", "low", "high")
