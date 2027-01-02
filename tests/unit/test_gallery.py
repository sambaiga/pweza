"""Tests of the documentation gallery: every chart is drawn on every engine from the synthetic data."""

from pathlib import Path
import re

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
    assert len(written) == 105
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
        "overlap.svg",
        "routes.svg",
        "checklist.svg",
        "gauge.svg",
    } <= set(written)
    assert all((tmp_path / "gallery" / name).stat().st_size > 2000 for name in written)


def test_the_gallery_page_lists_every_chart_on_every_engine_and_is_generated_from_the_charts(tmp_path):
    _gallery.write_gallery(tmp_path / "out" / "gallery")
    written = {path.name for path in (tmp_path / "out" / "gallery").iterdir() if path.suffix == ".svg"}
    _gallery.write_gallery_tabs(tmp_path)
    listed = set(re.findall(r"gallery/([\w-]+\.svg)", (tmp_path / "_gallery_tabs.inc").read_text(encoding="utf-8")))
    charts = {name for name in written if name.rsplit("-", 1)[-1].removesuffix(".svg") in _gallery.BACKENDS}
    assert listed == charts
    page = (Path(_gallery.__file__).parent / "gallery.rst").read_text(encoding="utf-8")
    assert ".. include:: _gallery_tabs.inc" in page and "tab-set" not in page


def test_every_gallery_chart_has_a_group_and_a_page_section_that_exists():
    docs = Path(_gallery.__file__).parent
    for name, (_, target) in _gallery.CATALOGUE.items():
        page, _, anchor = target.partition("#")
        text = (docs / page.replace(".html", ".md")).read_text(encoding="utf-8")
        headings = {
            re.sub(r"[^\w\s-]", "", line.lstrip("# ").strip().lower()).replace(" ", "-")
            for line in text.splitlines()
            if line.startswith("## ")
        }
        assert anchor in headings, f"{name} links to {target}, which has no such section"
    assert set(_gallery.charts("matplotlib")) == set(_gallery.CATALOGUE)
