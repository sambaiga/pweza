import itertools

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.charts.histogram import HistogramSpec, expected_count, label_start
from pweza.errors import MissingColumnError


def uniform_values() -> pd.DataFrame:
    return pd.DataFrame({"p": np.linspace(0.005, 0.995, 200)})


def test_the_counts_of_a_uniform_sample_are_equal_and_the_expected_level_is_their_mean():
    figure = pw.histogram(uniform_values(), "p", bins=10, span=(0, 1), expected="uniform", backend="matplotlib")
    axes = figure.axes[0]
    heights = [patch.get_height() for patch in axes.patches]
    assert heights == [20.0] * 10
    assert axes.collections[0].get_segments()[0][0][1] == pytest.approx(20.0)


def test_the_bars_cover_the_span_without_a_gap():
    figure = pw.histogram(uniform_values(), "p", bins=5, span=(0, 1), backend="matplotlib")
    edges = [(patch.get_x(), patch.get_x() + patch.get_width()) for patch in figure.axes[0].patches]
    assert edges[0][0] == 0 and edges[-1][1] == pytest.approx(1.0)
    assert all(left[1] == pytest.approx(right[0]) for left, right in itertools.pairwise(edges))


def test_the_expected_count_follows_the_argument():
    assert expected_count("uniform", 200, 10) == 20.0
    assert expected_count(7, 200, 10) == 7.0
    assert expected_count(None, 200, 10) is None
    with pytest.raises(ValueError, match="expected must be 'uniform'"):
        expected_count("normal", 200, 10)
    with pytest.raises(ValueError, match="below zero"):
        expected_count(-1, 200, 10)


def test_too_few_values_no_bins_and_a_missing_column_are_refused():
    with pytest.raises(ValueError, match="at least 2 values"):
        pw.histogram(pd.DataFrame({"p": [0.5]}), "p", backend="matplotlib")
    with pytest.raises(ValueError, match="bins must be at least 1"):
        pw.histogram(uniform_values(), "p", bins=0, backend="matplotlib")
    with pytest.raises(MissingColumnError):
        pw.histogram(uniform_values(), "nothing", backend="matplotlib")


def test_missing_values_are_not_counted():
    frame = pd.concat([uniform_values(), pd.DataFrame({"p": [np.nan] * 5})])
    figure = pw.histogram(frame, "p", bins=10, span=(0, 1), backend="matplotlib")
    assert sum(patch.get_height() for patch in figure.axes[0].patches) == 200


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_it_draws_on_every_engine(backend, tmp_path):
    figure = pw.histogram(uniform_values(), "p", expected="uniform", size="phone", backend=backend)
    assert pw.save(figure, tmp_path / "histogram.png").stat().st_size > 1000


def test_the_name_of_the_expected_level_starts_over_the_lowest_bars():
    counts = np.array([30, 28, 12, 10, 11, 25, 40])
    spec = HistogramSpec(np.arange(8.0), counts, 20.0, "Uniform")
    assert label_start(spec, bins_wide=3) == 2
    assert label_start(spec, bins_wide=9) == 0
