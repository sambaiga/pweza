"""Tests of the documentation gallery: every chart is drawn on every engine from the synthetic data."""

import _gallery
import pytest

pytestmark = pytest.mark.integration


def test_the_gallery_data_has_the_columns_the_charts_use():
    day = _gallery.feeder_day()
    assert {"hour", "load", "lower", "upper", "series"} <= set(day.columns)
    assert day.loc[day["series"] == "observed", "lower"].isna().all()
    assert len(_gallery.fold_errors()) == 24
    change = _gallery.skill_change()["change"]
    assert change.min() < 0 < change.max()


def test_a_figure_is_written_for_every_chart_and_engine(tmp_path):
    _gallery.write_gallery(tmp_path / "gallery")
    written = sorted(path.name for path in (tmp_path / "gallery").iterdir())
    assert len(written) == 99
    assert {"line-labelled-plotnine.svg", "heatmap-diverging-matplotlib.svg"} <= set(written)
    assert "line-letsplot.svg" in written
    assert "strip-matplotlib.svg" in written
    assert {
        f"{name}-{engine}.svg"
        for name in ("fan", "ridgeline", "forest", "intervals", "ranking", "waterfall", "reliability", "folds")
        for engine in _gallery.BACKENDS
    } <= set(written)
    assert {
        "flow.svg",
        "stack.svg",
        "procedure.svg",
        "flowchart.svg",
        "contrast.svg",
        "lanes.svg",
        "timeline.svg",
        "nested.svg",
        "gauge.svg",
    } <= set(written)
    assert all((tmp_path / "gallery" / name).stat().st_size > 2000 for name in written)
