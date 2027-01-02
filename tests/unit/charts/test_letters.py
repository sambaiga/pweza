"""Tests of the letter-value boxes and the box-only form of the strip chart."""

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.charts.letters import CENTRE_SHARE, TAIL_SHARE, letter_rectangles, outliers
from pweza.errors import UnknownChoiceError, UnsupportedFeatureError


def large_frame() -> pd.DataFrame:
    generator = np.random.default_rng(8)
    return pd.DataFrame(
        {
            "day": ["Mon"] * 500 + ["Tue"] * 500,
            "load": np.concatenate([generator.gamma(3, 0.5, 500), generator.gamma(3, 0.8, 500)]),
        }
    )


def test_each_level_is_narrower_and_paler_than_the_one_inside_it():
    dots = pd.DataFrame({"centre": 1.0, "group": "", "y": np.arange(256.0)})
    boxes = letter_rectangles(dots, 0.3)
    widths = (boxes["right"] - boxes["left"]).tolist()
    assert widths == sorted(widths, reverse=True) and widths[0] == pytest.approx(0.6)
    assert boxes["share"].iloc[0] == pytest.approx(CENTRE_SHARE) and boxes["share"].iloc[-1] == pytest.approx(
        TAIL_SHARE
    )
    assert boxes["share"].is_monotonic_increasing


def test_the_outliers_are_the_values_beyond_the_outermost_box():
    dots = pd.DataFrame({"centre": 1.0, "group": "", "y": np.arange(256.0)})
    boxes = letter_rectangles(dots, 0.3)
    beyond = outliers(dots, boxes)
    assert len(beyond) > 0 and ((beyond["y"] < boxes["low"].min()) | (beyond["y"] > boxes["high"].max())).all()


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
@pytest.mark.parametrize(
    "options", [{"boxes": "letters"}, {"boxes": "letters", "points": False}, {"boxes": True, "points": False}]
)
def test_letter_boxes_and_box_only_forms_draw_on_every_engine(backend, options):
    assert pw.strip(large_frame(), "day", "load", backend=backend, **options) is not None


def test_letter_boxes_take_the_colour_of_their_group_with_by():
    frame = large_frame().assign(season=lambda table: np.where(np.arange(len(table)) % 2 == 0, "Dry", "Wet"))
    figure = pw.strip(frame, "day", "load", by="season", boxes="letters", points=False, backend="matplotlib")
    assert [text.get_text() for text in figure.axes[0].get_legend().get_texts()] == ["Dry", "Wet"]


def test_a_box_only_strip_shows_fewer_marks_than_the_strip_with_dots():
    with_dots = pw.strip(large_frame(), "day", "load", boxes=True, backend="matplotlib")
    without = pw.strip(large_frame(), "day", "load", boxes=True, points=False, backend="matplotlib")
    assert sum(len(c.get_offsets()) for c in without.axes[0].collections) < sum(
        len(c.get_offsets()) for c in with_dots.axes[0].collections
    )


def test_unknown_boxes_and_empty_combinations_are_refused():
    frame = large_frame()
    with pytest.raises(UnknownChoiceError):
        pw.strip(frame, "day", "load", boxes="violin")
    with pytest.raises(UnsupportedFeatureError, match="nothing to draw"):
        pw.strip(frame, "day", "load", points=False)
    with pytest.raises(UnsupportedFeatureError, match="drop one"):
        pw.strip(frame, "day", "load", boxes="letters", clouds=True)
