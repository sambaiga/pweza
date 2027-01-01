import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.charts.preparation import group_colours
from pweza.errors import MissingColumnError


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
