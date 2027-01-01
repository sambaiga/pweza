import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.axes import AxisLimits
from pweza.charts.value import ValueSpec, best_points
from pweza.errors import MissingColumnError


def values() -> pd.DataFrame:
    ratio = np.logspace(-2, 0, 21)
    rows = [
        (name, r, 0.9 - abs(np.log10(r / centre)))
        for name, centre in (("forecast", 0.1), ("other", 0.4))
        for r in ratio
    ]
    return pd.DataFrame(rows, columns=["model", "ratio", "value"])


def test_the_zero_line_is_drawn_and_each_curve_is_named_at_its_end():
    figure = pw.value_curves(values(), "ratio", "value", by="model", backend="matplotlib")
    axes = figure.axes[0]
    assert list(axes.lines[0].get_ydata()) == [0.0, 0.0]
    assert sorted(text.get_text() for text in axes.texts) == ["Forecast", "Other"]
    assert axes.get_legend() is None


def test_the_best_ratio_of_each_curve_is_the_one_marked():
    frame = values()
    spec = ValueSpec(
        "ratio",
        "value",
        "model",
        True,
        True,
        ["forecast", "other"],
        ["#000000", "#111111"],
        AxisLimits(0.0, 1.0, (0.0, 1.0)),
    )
    best = best_points(frame, spec)
    assert best["model"].tolist() == ["forecast", "other"]
    assert best["ratio"].tolist() == pytest.approx([0.1, 0.4], rel=0.3)
    assert best["value"].tolist() == [frame[frame["model"] == name]["value"].max() for name in ("forecast", "other")]


def test_the_ratio_axis_is_logarithmic_unless_asked_otherwise():
    assert pw.value_curves(values(), "ratio", "value", backend="matplotlib").axes[0].get_xscale() == "log"
    assert pw.value_curves(values(), "ratio", "value", log=False, backend="matplotlib").axes[0].get_xscale() == "linear"


def test_a_name_written_over_the_top_curve_stays_inside_the_axis():
    figure = pw.value_curves(values(), "ratio", "value", by="model", backend="matplotlib")
    axes = figure.axes[0]
    top = axes.get_ylim()[1]
    assert all(text.get_position()[1] < top for text in axes.texts)


def test_a_ratio_not_above_zero_on_a_log_axis_and_a_missing_column_are_refused():
    with pytest.raises(ValueError, match="above zero"):
        pw.value_curves(values().assign(ratio=0.0), "ratio", "value", backend="matplotlib")
    with pytest.raises(MissingColumnError):
        pw.value_curves(values(), "ratio", "nothing", backend="matplotlib")
    with pytest.raises(ValueError, match="at least one row"):
        pw.value_curves(values().assign(value=np.nan), "ratio", "value", backend="matplotlib")


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_it_draws_on_every_engine(backend, tmp_path):
    figure = pw.value_curves(values(), "ratio", "value", by="model", size="phone", backend=backend)
    assert pw.save(figure, tmp_path / "value.png").stat().st_size > 1000


def test_a_curve_is_named_above_its_best_point_and_not_at_its_end():
    frame = values()
    figure = pw.value_curves(frame, "ratio", "value", by="model", backend="matplotlib")
    for text in figure.axes[0].texts:
        curve = frame[frame["model"] == text.get_text().lower()]
        best = curve.loc[curve["value"].idxmax()]
        assert text.get_position()[0] == pytest.approx(best["ratio"])
        assert text.get_position()[1] > best["value"]
