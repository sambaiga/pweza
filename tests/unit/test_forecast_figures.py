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
