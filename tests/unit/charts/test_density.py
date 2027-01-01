import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.charts.density import Curve, label_sides
from pweza.errors import MissingColumnError


def skies() -> pd.DataFrame:
    generator = np.random.default_rng(3)
    return pd.DataFrame(
        {
            "sky": ["clear"] * 200 + ["cloudy"] * 200,
            "load": np.concatenate([generator.normal(10, 4, 200), generator.normal(27, 6, 200)]),
        }
    )


def curve(peak_at: float) -> Curve:
    return Curve("a", "#000000", "#000000", np.zeros(2), 0.0, 0.0, peak_at, 1.0, "a")


def test_labels_of_neighbouring_curves_lean_away_from_each_other_and_a_single_curve_is_centred():
    assert label_sides([curve(27.0), curve(10.0)]) == ["left", "right"]
    assert label_sides([curve(5.0)]) == ["centre"]
    assert label_sides([curve(1.0), curve(5.0), curve(9.0), curve(13.0)]) == ["right", "right", "left", "left"]


def test_each_group_is_named_with_its_median_and_drawn_with_a_dashed_median_line():
    figure = pw.density(skies(), "load", by="sky", unit="kW", backend="matplotlib")
    axes = figure.axes[0]
    labels = [text.get_text() for text in axes.texts]
    assert labels[0].startswith("Clear\n(median 1") and labels[1].startswith("Cloudy\n(median 2") and "kW" in labels[1]
    assert sum(line.get_linestyle() == "--" for line in axes.lines) == 2
    assert len(axes.collections) == 2 and len(axes.get_yticks()) == 0


def test_the_medians_can_be_left_out_and_a_single_curve_needs_no_group_column():
    figure = pw.density(skies(), "load", medians=False, backend="matplotlib")
    axes = figure.axes[0]
    assert [text.get_text() for text in axes.texts] == [""] and not any(
        line.get_linestyle() == "--" for line in axes.lines
    )


def test_the_limits_leave_room_for_the_labels_beyond_the_data():
    figure = pw.density(skies(), "load", by="sky", unit="kW", backend="matplotlib")
    low, high = figure.axes[0].get_xlim()
    assert low < skies()["load"].min() and high > skies()["load"].max() - 1


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_the_density_chart_draws_on_every_engine(backend, tmp_path):
    figure = pw.density(skies(), "load", by="sky", unit="kW", backend=backend)
    assert pw.save(figure, tmp_path / "density.png").stat().st_size > 1000


def test_an_unknown_column_is_refused():
    with pytest.raises(MissingColumnError, match="'nope'"):
        pw.density(skies(), "nope", backend="matplotlib")


def test_a_group_with_one_value_is_named_in_the_error():
    frame = pd.DataFrame({"value": [1.0, 2.0, 3.0], "group": ["a", "a", "lonely"]})
    with pytest.raises(ValueError, match="the group 'lonely' has 1 finite values"):
        pw.density(frame, "value", by="group", backend="matplotlib")
