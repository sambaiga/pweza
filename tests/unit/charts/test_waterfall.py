"""Tests of the waterfall chart."""

import pandas as pd
import pytest

import pweza as pw
from pweza.charts.waterfall import build_spec, connectors

pytestmark = pytest.mark.unit

STEPS = pd.DataFrame({"step": ["start", "gain", "loss", "end"], "value": [10.0, -3.0, 1.0, 8.0]})


def build(lower_is_better=True):
    from pweza.charts.preparation import prepare

    setup = prepare(
        STEPS,
        {"label": "step", "value": "value"},
        title=None,
        xlabel=None,
        ylabel="",
        default_horizontal="Value",
        default_vertical="",
        size="half",
        backend="matplotlib",
        style=None,
        kind="cloud",
    )
    return build_spec(setup, STEPS["value"].to_numpy(), list(STEPS["step"]), {"start", "end"}, lower_is_better, 1)


def test_a_change_floats_from_the_level_reached_and_a_total_stands_on_zero():
    spec = build()
    assert spec.bottoms.tolist() == [0.0, 7.0, 7.0, 0.0]
    assert spec.tops.tolist() == [10.0, 10.0, 8.0, 8.0]
    assert spec.levels.tolist() == [10.0, 7.0, 8.0, 8.0]


def test_a_fall_is_the_subject_colour_and_a_rise_the_highlight_when_lower_is_better():
    palette = pw.current_style().palette
    spec = build()
    assert spec.colours == [palette.grey_dark, palette.subject, palette.highlight, palette.grey_dark]
    flipped = build(lower_is_better=False)
    assert flipped.colours[1:3] == [palette.highlight, palette.subject]


def test_changes_are_written_with_a_sign_and_totals_without():
    assert build().texts == ["10.0", "\u22123.0", "+1.0", "8.0"]


def test_connectors_join_each_bar_to_the_next_at_the_level_reached():
    spec = build()
    joined = connectors(spec)
    assert joined["level"].tolist() == [10.0, 7.0, 8.0]
    assert len(joined) == len(STEPS) - 1


def test_the_limits_hold_every_bar_and_zero():
    spec = build()
    assert spec.limits[0] <= 0.0 and spec.limits[1] >= 10.0


def test_the_first_step_is_on_top_of_the_matplotlib_figure():
    axes = pw.waterfall(STEPS, "step", "value", totals=["start", "end"], backend="matplotlib").axes[0]
    assert [label.get_text() for label in axes.get_yticklabels()] == ["Start", "Gain", "Loss", "End"]


def test_every_engine_draws_the_waterfall(backend):
    assert pw.waterfall(STEPS, "step", "value", totals=["start", "end"], backend=backend) is not None


def test_a_single_step_has_no_connector_and_an_unknown_total_is_refused():
    assert pw.waterfall(STEPS.head(1), "step", "value", totals=["start"], backend="matplotlib") is not None
    with pytest.raises(ValueError, match="not steps"):
        pw.waterfall(STEPS, "step", "value", totals=["nothing"])
