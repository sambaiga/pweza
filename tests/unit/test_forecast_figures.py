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
