import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.charts.ridgeline import share_text
from pweza.errors import MissingColumnError


def errors() -> pd.DataFrame:
    generator = np.random.default_rng(5)
    spreads = {"household": 1.0, "feeder": 0.5, "substation": 0.15}
    return pd.concat(
        [pd.DataFrame({"error": generator.normal(0.0, spread, 200), "level": name}) for name, spread in spreads.items()]
    )


def test_a_share_is_a_whole_percent_and_empty_without_a_band():
    assert share_text(0.4321) == "43%" and share_text(1.0) == "100%" and share_text(None) == ""


def test_the_ridges_are_ordered_by_median_and_the_shares_are_the_fraction_inside_the_band():
    frame = pd.DataFrame({"v": [0.0, 0.1, 5.0, 5.1, 5.2, 0.2, 0.3, 4.0], "g": list("aabbbaab")})
    figure = pw.ridgeline(frame, "v", "g", band=(-1.0, 1.0), backend="matplotlib")
    axes = figure.axes[0]
    assert [label.get_text() for label in axes.get_yticklabels()] == ["A", "B"]  # a has the lower median
    assert [text.get_text() for text in axes.texts] == ["100%", "0%", "In band"]


def test_without_a_band_there_is_no_column_and_no_shaded_window():
    figure = pw.ridgeline(errors(), "error", "level", backend="matplotlib")
    axes = figure.axes[0]
    assert not axes.texts and not axes.patches


def test_a_band_is_shaded_behind_every_ridge():
    figure = pw.ridgeline(errors(), "error", "level", band=(-0.5, 0.5), backend="matplotlib")
    assert len(figure.axes[0].patches) == 1


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [({"band": (1.0, 0.0)}, "must start before it ends")],
)
def test_a_band_that_ends_before_it_starts_is_refused(kwargs, message):
    with pytest.raises(ValueError, match=message):
        pw.ridgeline(errors(), "error", "level", backend="matplotlib", **kwargs)


def test_a_group_with_one_value_is_named_in_the_error():
    frame = pd.concat([errors(), pd.DataFrame({"error": [0.1], "level": "lonely"})])
    with pytest.raises(ValueError, match="'lonely' has 1 finite values"):
        pw.ridgeline(frame, "error", "level", backend="matplotlib")


def test_a_missing_column_is_named():
    with pytest.raises(MissingColumnError):
        pw.ridgeline(errors(), "missing", "level", backend="matplotlib")


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_it_draws_on_every_engine_and_keeps_long_row_names_inside_a_phone_figure(backend, tmp_path):
    frame = errors().assign(level=lambda table: table["level"].map(lambda name: name + " of the low-voltage grid"))
    figure = pw.ridgeline(frame, "error", "level", band=(-0.5, 0.5), size="phone", backend=backend)
    assert pw.save(figure, tmp_path / "ridge.png").stat().st_size > 1000
    if backend == "matplotlib":
        renderer = figure._get_renderer()
        figure.draw(renderer)
        for label in figure.axes[0].get_yticklabels():
            assert label.get_window_extent(renderer).x0 >= -1
