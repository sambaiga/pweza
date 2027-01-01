"""Tests of the autocorrelation chart and of the autocorrelation it draws."""

import _gallery
import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.errors import MissingColumnError
from pweza.summaries import autocorrelation

pytestmark = pytest.mark.unit


def test_the_autocorrelation_of_a_short_series_matches_the_hand_computation():
    result = autocorrelation([1.0, 2.0, 3.0, 4.0], 2)
    assert result["lag"].tolist() == [0, 1, 2]
    assert result["acf"].tolist() == pytest.approx([1.0, 0.25, -0.3])


def test_a_sine_of_period_twelve_peaks_at_twelve():
    series = np.sin(2 * np.pi * np.arange(240) / 12)
    result = autocorrelation(series, 24).set_index("lag")["acf"]
    assert result[12] > 0.9 and result[6] < -0.9


@pytest.mark.parametrize("max_lag", [0, 4, 9])
def test_a_lag_outside_the_series_is_refused(max_lag):
    with pytest.raises(ValueError, match="max_lag"):
        autocorrelation([1.0, 2.0, 3.0, 4.0], max_lag)


def test_a_constant_series_has_no_autocorrelation():
    with pytest.raises(ValueError, match="constant"):
        autocorrelation([2.0, 2.0, 2.0], 1)


def test_the_numbers_quoted_on_the_page_hold_for_the_gallery_series():
    result = _gallery.hourly_load_autocorrelation().set_index("lag")["acf"]
    assert result[24] > 0.8 and result[12] < -0.6


FRAME = pd.DataFrame({"lag": range(8), "acf": [1.0, 0.6, 0.2, -0.1, -0.3, -0.1, 0.1, 0.3]})


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_the_chart_draws_on_every_engine(backend):
    figure = pw.acf(FRAME, "lag", "acf", band=0.2, window=(0, 3), retained=(1, 7), backend=backend)
    assert figure is not None


def marker_count(figure) -> int:
    from matplotlib.collections import PathCollection

    return sum(len(item.get_offsets()) for item in figure.axes[0].collections if isinstance(item, PathCollection))


def test_a_short_chart_marks_every_lag_and_a_long_one_only_the_retained():
    short = pw.acf(FRAME, "lag", "acf", retained=(1,), backend="matplotlib")
    many = pd.DataFrame({"lag": range(40), "acf": np.linspace(1, -1, 40)})
    long = pw.acf(many, "lag", "acf", retained=(1,), backend="matplotlib")
    assert [marker_count(short), marker_count(long)] == [8, 1]


def test_the_vertical_axis_stays_within_plus_and_minus_one():
    figure = pw.acf(FRAME, "lag", "acf", backend="matplotlib")
    bottom, top = figure.axes[0].get_ylim()
    assert bottom >= -1.0 and top <= 1.0


def test_a_missing_column_a_bad_band_and_a_reversed_window_are_refused():
    with pytest.raises(MissingColumnError):
        pw.acf(FRAME, "lag", "missing")
    with pytest.raises(ValueError, match="band"):
        pw.acf(FRAME, "lag", "acf", band=0.0)
    with pytest.raises(ValueError, match="window"):
        pw.acf(FRAME, "lag", "acf", window=(5, 2))
    with pytest.raises(ValueError, match="finite"):
        pw.acf(pd.DataFrame({"lag": [0, 1], "acf": [np.nan, np.nan]}), "lag", "acf")
