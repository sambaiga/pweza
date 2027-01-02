"""Tests of the geometry of the raincloud options of the strip chart."""

import numpy as np
import pandas as pd
import pytest

from pweza.charts.clouds import CLOUD_GAP, CLOUD_WIDTH, box_summary, cloud_polygons


@pytest.fixture
def sample() -> tuple[pd.Series, pd.Series]:
    generator = np.random.default_rng(0)
    positions = pd.Series([1] * 200 + [2] * 200)
    values = pd.Series(np.concatenate([generator.normal(0, 1, 200), generator.normal(3, 0.3, 200)]))
    return positions, values


def test_a_cloud_lies_to_the_left_of_its_category_and_is_closed(sample):
    outline = cloud_polygons(*sample)
    for key, cloud in outline.groupby("position"):
        position = float(str(key))
        assert cloud["x"].max() == pytest.approx(position - CLOUD_GAP)
        assert cloud["x"].iloc[0] == cloud["x"].iloc[-1]
        assert cloud["x"].min() >= position - CLOUD_GAP - CLOUD_WIDTH - 1e-9


def test_the_tallest_cloud_reaches_the_full_width_and_a_narrower_spread_is_taller(sample):
    outline = cloud_polygons(*sample)
    reach = outline.assign(reach=lambda frame: frame["position"] - CLOUD_GAP - frame["x"]).groupby("position")["reach"]
    assert reach.max().max() == pytest.approx(CLOUD_WIDTH)
    assert reach.max().idxmax() == 2  # the group with the spread of 0.3 has the higher peak


def test_a_category_with_one_observation_has_no_cloud():
    with pytest.raises(ValueError, match="at least two"):
        cloud_polygons(pd.Series([1, 2, 2]), pd.Series([1.0, 2.0, 3.0]))


def test_the_box_holds_the_quartiles_and_the_median():
    summary = box_summary(pd.Series([1] * 9), pd.Series(np.arange(1.0, 10.0)))
    row = summary.iloc[0]
    assert (row["first"], row["median"], row["third"]) == (3.0, 5.0, 7.0)
    assert (row["low"], row["high"]) == (1.0, 9.0)


def test_a_far_outlier_is_left_outside_the_whisker():
    values = pd.Series([1.0, 2, 3, 4, 5, 6, 7, 8, 40.0])
    assert box_summary(pd.Series([1] * 9), values).iloc[0]["high"] == 8.0
