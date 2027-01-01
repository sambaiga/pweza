"""Tests of the case examples of the documentation: the data carry what the pages say, and each figure is drawn."""

import _case_figures
import numpy as np
import pytest

pytestmark = pytest.mark.unit
NAMES = {
    "case-group-index",
    "case-group-pvalues",
    "case-group-flags",
    "case-group-detection",
    "case-battery-survival",
    "case-battery-value",
    "case-battery-quotes",
    "case-rains-onset",
    "case-rains-loss",
    "case-rains-skill",
    "case-rains-dipole",
}


def test_every_figure_of_the_three_case_pages_is_drawn():
    assert set(_case_figures.case_figures()) == NAMES


def test_the_silhouette_index_is_highest_at_four_groups():
    frame = _case_figures.group_selection()
    assert frame.loc[frame["silhouette"].idxmax(), "groups"] == 4


def test_the_corrected_rule_flags_fewer_households_than_the_uncorrected_threshold():
    flagged = _case_figures.flagged_households(_case_figures.household_p_values()["p_value"])
    counts = dict(zip(flagged["rule"], flagged["flagged"], strict=True))
    assert counts == {"Uncorrected": 65, "Benjamini-Hochberg": 26}


def test_no_household_is_flagged_when_every_p_value_is_large():
    import pandas as pd

    flagged = _case_figures.flagged_households(pd.Series(np.linspace(0.5, 0.99, 50)))
    assert flagged["flagged"].tolist() == [0, 0]


def test_the_best_planting_day_is_inside_the_range_and_not_at_its_edge():
    loss = _case_figures.planting_loss()
    best = loss.loc[loss["loss"].idxmin(), "day"]
    assert loss["day"].min() < best < loss["day"].max()
    assert best == 318


def test_the_posterior_holds_skill_longer_than_the_seasonal_outlook():
    skill = _case_figures.brier_skill()
    last = {name: group.loc[group["skill"] > 0, "lead"].max() for name, group in skill.groupby("forecast")}
    assert last == {"Posterior": 21, "Seasonal outlook": 16}


def test_five_of_the_six_late_seasons_have_a_negative_dipole_index():
    seasons = _case_figures.dipole_seasons()
    late = seasons[seasons["late"]]
    assert (len(late), int((late["dipole"] < 0).sum())) == (6, 5)


def test_the_quoted_interval_narrows_as_the_prior_carries_more_knowledge():
    quoted = _case_figures.quoted_life()
    width = (quoted["high"] - quoted["low"]).tolist()
    assert width == sorted(width, reverse=True)
