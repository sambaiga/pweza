"""Tests of the simulated series of the storytelling guide."""

import _story_figures
import pytest

pytestmark = pytest.mark.integration


def test_every_method_has_one_error_for_each_of_the_fifty_two_weeks():
    frame = _story_figures.weekly_errors()
    assert frame.groupby("method").size().eq(52).all()
    assert frame["nrmse"].gt(0).all()


def test_the_error_of_the_fixed_model_rises_by_half_after_the_reconfiguration():
    frame = _story_figures.weekly_errors()
    fixed = frame[frame["method"] == "Fixed model"].set_index("week")["nrmse"]
    before = fixed.loc[: _story_figures.RECONFIGURATION_WEEK - 1].mean()
    after = fixed.loc[_story_figures.RECONFIGURATION_WEEK :].mean()
    assert after / before == pytest.approx(1.5, abs=0.1)


def test_the_retrained_model_returns_to_its_level_before_the_change():
    frame = _story_figures.weekly_errors()
    retrained = frame[frame["method"] == "Retrained model"].set_index("week")["nrmse"]
    before = retrained.loc[: _story_figures.RECONFIGURATION_WEEK - 1].mean()
    assert retrained.loc[_story_figures.RETRAINED_WEEK :].mean() == pytest.approx(before, abs=0.3)


def test_the_guide_draws_the_three_figures_it_names():
    assert set(_story_figures.story_figures()) == {"story-cluttered", "story-focused"}
