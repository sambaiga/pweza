"""Tests of the contour chart."""

import _gallery
import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.errors import MissingColumnError, UnknownChoiceError

pytestmark = pytest.mark.unit


def grid(size: int = 6) -> pd.DataFrame:
    values = np.arange(size, dtype=float)
    first, second = np.meshgrid(values, values)
    return pd.DataFrame(
        {"a": first.ravel(), "b": second.ravel(), "score": ((first - 2) ** 2 + (second - 3) ** 2).ravel()}
    )


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_the_chart_draws_on_every_engine(backend):
    assert pw.contour(grid(), "a", "b", "score", mark="min", mark_label="Best", backend=backend) is not None


def test_the_marked_point_is_the_lowest_or_the_highest():
    low = pw.contour(grid(), "a", "b", "score", mark="min", backend="matplotlib").axes[0]
    high = pw.contour(grid(), "a", "b", "score", mark="max", backend="matplotlib").axes[0]
    assert tuple(low.collections[-1].get_offsets()[0]) == (2.0, 3.0)
    assert tuple(high.collections[-1].get_offsets()[0]) == (5.0, 0.0)


def test_the_numbers_quoted_on_the_page_hold_for_the_gallery_surface():
    surface = _gallery.score_surface()
    best = surface.loc[surface["score"].idxmin()]
    assert 0.9 < best["forecast"] < 1.2 and 1.0 < best["reference"] < 1.3


def test_the_axes_end_at_the_grid_and_carry_no_tick_beyond_it():
    axes = pw.contour(grid(), "a", "b", "score", backend="matplotlib").axes[0]
    assert axes.get_xlim() == (0.0, 5.0) and max(axes.get_xticks()) <= 5.0


def test_an_incomplete_or_repeated_grid_is_refused():
    with pytest.raises(ValueError, match="every combination"):
        pw.contour(grid().iloc[:-1], "a", "b", "score")
    with pytest.raises(ValueError, match="every combination"):
        pw.contour(pd.concat([grid(), grid().iloc[:1]]), "a", "b", "score")


def test_a_missing_value_a_bad_mark_and_few_levels_are_refused():
    with pytest.raises(ValueError, match="every grid point"):
        pw.contour(grid().assign(score=lambda table: table["score"].where(table.index > 0)), "a", "b", "score")
    with pytest.raises(UnknownChoiceError, match="min, max"):
        pw.contour(grid(), "a", "b", "score", mark="middle")
    with pytest.raises(ValueError, match="levels"):
        pw.contour(grid(), "a", "b", "score", levels=1)
    with pytest.raises(MissingColumnError):
        pw.contour(grid(), "a", "b", "missing")
