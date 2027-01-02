"""Tests of the simulated days of the forecast examples."""

import _forecast_figures
import pytest

pytestmark = pytest.mark.integration


def test_the_calm_day_stays_inside_the_outer_band():
    calm, _ = _forecast_figures.contrast_days()
    assert _forecast_figures.share_inside(calm) == 1.0


def test_the_passing_cloud_takes_observations_out_of_the_band():
    _, disturbed = _forecast_figures.contrast_days()
    share = _forecast_figures.share_inside(disturbed)
    assert 0.7 < share < 0.9


def test_only_the_cloud_hours_differ_between_the_days():
    calm, disturbed = _forecast_figures.contrast_days()
    changed = calm["observed"] != disturbed["observed"]
    assert disturbed.loc[changed, "hour"].between(11, 15).all()
    assert changed.sum() == 7


def test_share_inside_counts_the_band_edges_as_inside():
    day = _forecast_figures.forecast_day().head(2).copy()
    day["observed"] = [day["lower_10"].iloc[0], day["upper_10"].iloc[1] + 1]
    assert _forecast_figures.share_inside(day) == 0.5


def test_one_day_in_a_hundred_the_heavy_tail_errs_by_nine_and_a_half_kilowatts_and_the_light_tail_by_five_and_a_half():
    quantiles = _forecast_figures.tail_quantiles()
    assert quantiles["heavy tail"] == pytest.approx(9.5, abs=0.05)
    assert quantiles["light tail"] == pytest.approx(5.4, abs=0.05)


def test_the_tail_curves_have_no_zero_share_and_fall_with_the_error():
    curves = _forecast_figures.tail_curves()
    assert (curves["probability"] > 0).all()
    for _, part in curves.groupby("model"):
        assert part["probability"].is_monotonic_decreasing


def test_the_staircase_gap_is_the_mean_distance_between_the_two_quantile_functions():
    frame, gap = _forecast_figures.quantile_steps()
    observed = frame[frame["series"] == "observed"]
    spread = (observed["high"] - observed["low"]).iloc[1:]
    assert gap == pytest.approx(spread.mean())
    assert gap == pytest.approx(3.0, abs=0.05)


def test_the_staircase_starts_at_probability_zero_with_the_first_value_repeated():
    frame, _ = _forecast_figures.quantile_steps(levels=4)
    part = frame[frame["series"] == "forecast"]
    assert part["probability"].tolist() == [0.0, 0.25, 0.5, 0.75, 1.0]
    assert part["load"].iloc[0] == part["load"].iloc[1]


def test_the_gap_widens_to_more_than_ten_kilowatts_in_the_upper_tail():
    frame, _ = _forecast_figures.quantile_steps()
    observed = frame[frame["series"] == "observed"]
    assert (observed["high"] - observed["low"]).max() > 10


def test_the_repaired_method_covers_near_the_nominal_level_and_the_baseline_falls_short_on_every_feeder():
    table = _forecast_figures.coverage_intervals()
    repaired = table[table["method"] == "repaired"]["coverage"]
    baseline = table[table["method"] == "quantile regression"]["coverage"]
    assert repaired.mean() == pytest.approx(0.895, abs=0.005)
    assert baseline.mean() == pytest.approx(0.80, abs=0.005)
    assert baseline.min() > 0.77 and baseline.max() < 0.84
    assert (repaired - 0.9).abs().max() < 0.03
    assert (table["low"] < table["coverage"]).all() and (table["coverage"] < table["high"]).all()


def test_the_error_steps_add_up_to_the_tuned_level():
    steps = _forecast_figures.error_steps()
    assert steps["nrmse"].iloc[0] + steps["nrmse"].iloc[1:-1].sum() == pytest.approx(steps["nrmse"].iloc[-1])


def test_the_neural_method_is_the_one_that_improves_most_between_the_two_years():
    errors = _forecast_figures.slope_errors()
    change = (
        errors[errors["year"] == 2024].set_index("method")["nrmse"]
        - errors[errors["year"] == 2023].set_index("method")["nrmse"]
    )
    assert change.idxmin() == "Neural"
    assert change["Neural"] == pytest.approx(-0.08)


def test_the_lagged_load_is_the_largest_importance():
    table = _forecast_figures.feature_importance()
    assert table.loc[table["importance"].idxmax(), "feature"] == "Lagged load"


def test_the_prose_numbers_of_the_ranking_and_the_waterfall_hold():
    table = _forecast_figures.feature_importance().sort_values("importance", ascending=False)
    assert table["importance"].iloc[0] == 31.5
    assert table["importance"].iloc[0] - table["importance"].iloc[1] == pytest.approx(9.1)
    steps = _forecast_figures.error_steps()
    assert steps["nrmse"].iloc[0] - steps["nrmse"].iloc[-1] == pytest.approx(0.15)
    errors = _forecast_figures.slope_errors()
    before = errors[errors["year"] == 2023].sort_values("nrmse")["method"].tolist()
    after = errors[errors["year"] == 2024].sort_values("nrmse")["method"].tolist()
    assert before.index("Neural") == 1 and after.index("Neural") == 0


def test_the_linear_errors_are_symmetric_and_the_boosting_errors_are_skewed_to_large_positive_values():
    samples = _forecast_figures.residual_samples()
    linear = samples[samples["model"] == "Linear"]["error"]
    boosting = samples[samples["model"] == "Boosting"]["error"]
    assert abs(linear.skew()) < 0.3
    assert boosting.skew() > 0.8
    assert boosting.mean() == pytest.approx(0.0, abs=0.25)


def test_the_bracket_scores_are_lowest_for_the_neural_model_and_inside_their_range():
    scores = _forecast_figures.bracket_scores()
    assert scores.loc[scores["nrmse"].idxmin(), "model"] == "Neural"
    assert (scores["lower"] < scores["nrmse"]).all() and (scores["nrmse"] < scores["upper"]).all()
