"""Tests of the data behind the backtest examples: each has the property the example relies on."""

import _backtest_figures
import numpy as np
import pandas as pd
import pytest

pytestmark = pytest.mark.integration


def test_each_test_window_follows_its_training_window_and_folds_move_forward():
    windows = _backtest_figures.fold_windows()
    wide = windows.pivot_table(index="fold", columns="part", values=["start", "end"], aggfunc="first")
    assert (wide[("start", "test")] >= wide[("end", "train")]).all()
    assert wide[("start", "test")].is_monotonic_increasing
    assert (wide[("end", "test")].iloc[:-1].to_numpy() <= wide[("start", "test")].iloc[1:].to_numpy()).all()


def test_the_coverage_has_three_repeats_on_every_fold_and_quantile_regression_falls_short():
    coverage = _backtest_figures.fold_coverage()
    assert (coverage.groupby(["method", "fold"]).size() == 3).all()
    means = coverage.groupby("method")["coverage"].mean()
    assert means["quantile regression"] < means["conformal"] < means["FPQR"] + 0.02
    assert means["quantile regression"] < 0.9


def test_the_better_method_is_also_the_steadier_one_on_the_daily_scores():
    scores = _backtest_figures.daily_scores()
    assert len(scores) == 4 * 90 and (scores["winkler"] > 0).all()
    spread = scores.groupby("method")["winkler"].std()
    assert spread["FPQR"] < spread["conformal"] < spread["quantile regression"]


def test_the_feeders_differ_in_scale_and_fpqr_is_best_on_each():
    summary = _backtest_figures.dataset_summary()
    assert summary.groupby("dataset")["winkler"].mean().max() / summary.groupby("dataset")["winkler"].mean().min() > 5
    best = summary.loc[summary.groupby("dataset")["winkler"].idxmin(), "method"]
    assert set(best) == {"FPQR"}


def test_the_effects_have_intervals_that_hold_their_estimates_and_one_row_without_noise():
    effects = _backtest_figures.effects()
    assert ((effects["low"] <= effects["change"]) & (effects["change"] <= effects["high"])).all()
    assert effects["noise"].isna().sum() == 1


def test_the_reliability_curves_and_the_interval_table_stay_inside_zero_to_one():
    curves, table = _backtest_figures.reliability_curves(), _backtest_figures.interval_table()
    assert curves["observed"].between(0, 1).all() and table["coverage"].between(0, 1).all()
    raw = curves[curves["forecast"] == "raw"]
    assert (
        np.abs(raw["observed"] - raw["level"]).max()
        > np.abs(
            curves.loc[curves["forecast"] == "recalibrated", "observed"].to_numpy() - raw["level"].to_numpy()
        ).max()
    )
    assert isinstance(table, pd.DataFrame) and sorted(table["level"].unique()) == [0.8, 0.9, 0.98]


def test_every_figure_of_the_backtest_and_the_slides_is_built():
    figures = {**_backtest_figures.backtest_figures(), **_backtest_figures.slide_figures()}
    assert len(figures) == 11 and all(figure is not None for figure in figures.values())


def test_the_winner_tests_have_all_three_outcomes_and_a_winner_only_where_p_is_below_five_per_cent():
    tests = _backtest_figures.winner_tests()
    assert tests["winner"].value_counts().to_dict() == {"Neither": 15, "Repaired better": 7, "Baseline better": 2}
    assert ((tests["p"] < 0.05) == (tests["winner"] != "Neither")).all()
