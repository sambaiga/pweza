import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.charts.preparation import group_colours
from pweza.errors import MissingColumnError, UnsupportedFeatureError


def points() -> pd.DataFrame:
    generator = np.random.default_rng(3)
    x = generator.normal(size=40)
    return pd.DataFrame(
        {
            "x": x,
            "y": x + generator.normal(0, 0.2, 40),
            "group": ["north"] * 20 + ["south"] * 20,
            "flag": [False] * 35 + [True] * 5,
        }
    )


def test_the_diagonal_gives_both_axes_the_same_limits_and_is_drawn_first():
    figure = pw.scatter(points(), "x", "y", identity=True, backend="matplotlib")
    axes = figure.axes[0]
    assert axes.get_xlim() == axes.get_ylim()
    assert list(axes.lines[0].get_xdata()) == list(axes.lines[0].get_ydata())


def test_each_group_is_named_once_and_there_is_no_legend():
    figure = pw.scatter(points(), "x", "y", by="group", backend="matplotlib")
    assert sorted(text.get_text() for text in figure.axes[0].texts) == ["North", "South"]
    assert figure.axes[0].get_legend() is None


def test_a_group_name_sits_above_its_highest_marker():
    frame = points()
    figure = pw.scatter(frame, "x", "y", by="group", backend="matplotlib")
    for text in figure.axes[0].texts:
        group = frame[frame["group"] == text.get_text().lower()]
        assert text.get_position()[1] > group["y"].max()
        assert text.get_position()[0] == pytest.approx(group.loc[group["y"].idxmax(), "x"])


def test_highlighted_rows_are_filled_in_the_highlight_colour():
    figure = pw.scatter(points(), "x", "y", highlight="flag", backend="matplotlib")
    filled = [collection for collection in figure.axes[0].collections if len(collection.get_offsets()) == 5]
    assert len(filled) == 1
    assert pw.OCEAN.highlight.lower() in {
        "#{:02x}{:02x}{:02x}".format(*tuple(int(channel * 255) for channel in filled[0].get_facecolor()[0][:3]))
    }


def test_no_group_takes_the_highlight_colour_when_points_are_highlighted():
    palette = pw.OCEAN
    assert palette.highlight not in group_colours(palette, 3, True)
    assert len(group_colours(palette, 3, True)) == 3
    assert palette.highlight in group_colours(palette, 2, False)


def test_rows_with_a_missing_value_are_left_out_and_an_empty_frame_is_refused():
    frame = points().assign(y=lambda table: table["y"].where(table.index != 0))
    figure = pw.scatter(frame, "x", "y", backend="matplotlib")
    assert sum(len(collection.get_offsets()) for collection in figure.axes[0].collections) == len(frame) - 1
    with pytest.raises(ValueError, match="at least one row"):
        pw.scatter(frame.assign(y=np.nan), "x", "y", backend="matplotlib")
    with pytest.raises(MissingColumnError):
        pw.scatter(points(), "x", "nothing", backend="matplotlib")


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_it_draws_on_every_engine(backend, tmp_path):
    figure = pw.scatter(points(), "x", "y", by="group", highlight="flag", identity=True, size="phone", backend=backend)
    assert pw.save(figure, tmp_path / "scatter.png").stat().st_size > 1000


LIMIT_FRAME = pd.DataFrame({"p": [3.0, 0.0, 6.0, -4.0], "q": [4.0, 5.0, 8.0, 3.0]})  # distances 5, 5, 10, 5


def test_a_limit_highlights_the_points_beyond_it_and_names_the_share():
    figure = pw.scatter(LIMIT_FRAME, "p", "q", limit=5.5, limit_label="Limit", backend="matplotlib")
    axes = figure.axes[0]
    assert [text.get_text() for text in axes.texts] == ["Limit: 25.0% beyond"]
    filled = [item for item in axes.collections if len(item.get_offsets()) == 1]
    assert len(filled) == 1


def test_a_limit_makes_the_scales_equal_and_holds_the_whole_circle_in_sight():
    axes = pw.scatter(LIMIT_FRAME, "p", "q", limit=12.0, backend="matplotlib").axes[0]
    assert axes.get_xlim() == axes.get_ylim()
    assert axes.get_ylim()[1] >= 12.0


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_a_limit_draws_on_every_engine(backend):
    assert pw.scatter(LIMIT_FRAME, "p", "q", limit=5.5, backend=backend) is not None


def test_a_limit_must_be_positive_and_cannot_meet_a_highlight():
    with pytest.raises(ValueError, match="limit"):
        pw.scatter(LIMIT_FRAME, "p", "q", limit=0.0)
    flagged = LIMIT_FRAME.assign(flag=[True, False, False, False])
    with pytest.raises(UnsupportedFeatureError, match="highlight"):
        pw.scatter(flagged, "p", "q", limit=5.0, highlight="flag")


def test_the_share_quoted_on_the_page_holds_for_the_gallery_power():
    import _gallery

    power = _gallery.apparent_power()
    share = float((np.hypot(power["active"], power["reactive"]) > 130.0).mean())
    assert 0.04 < share < 0.06
