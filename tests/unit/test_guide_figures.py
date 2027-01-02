"""Tests of the figures that illustrate the guide pages."""

import _guide_figures
import pytest

pytestmark = pytest.mark.integration

REFERENCED = (
    "story-cluttered",
    "story-focused",
    "quickstart-forecast",
    "forecast-qq",
    "forecast-brackets",
    "concept-contract",
    "diagram-workflow",
    "diagram-split",
    "diagram-gates",
    "diagram-contract",
    "diagram-screening",
    "diagram-overlap",
    "diagram-checklist",
    "diagram-routes",
    "diagram-groups",
    "diagram-recommend",
    "calibration-pit",
    "calibration-histogram",
    "calibration-coverage",
    "calibration-reliability",
    "group-index",
    "pvalue-histogram",
    "flag-counts",
    "detection-curves",
    "survival-curve",
    "value-curves-ratio",
    "forest-quoted-life",
    "onset-strip",
    "loss-curve",
    "skill-lines",
    "dipole-scatter",
    "line-subject",
    "line-dashed-points",
    "line-interval",
    "line-reference",
    "size-half",
    "size-phone",
    "aspect-tall",
    "aspect-wide",
    "scale-sequential",
    "scale-diverging",
    "scale-coverage",
    "scale-worst-best",
    "scale-blank-start",
    "dumbbell-conditions",
    "change-bars",
    "forecast-fan",
    "forecast-slope",
    "forecast-ranking",
    "forecast-waterfall",
    "forecast-coverage-intervals",
    "forecast-tail",
    "forecast-quantile-steps",
    "forecast-calm-day",
    "forecast-disturbed-day",
    "forecast-window",
    "forecast-significance",
    "forecast-bars",
    "forecast-widths",
    "forecast-density",
    "forecast-ridgeline",
    "forecast-heads",
    "forecast-levels",
    "forecast-dispersion",
    "palette-roles",
    "palette-ramps",
    "palette-vision",
    "coverage-by-hour",
    "pit-ecdf",
    "preset-ocean",
    "preset-night",
    "diagram-hierarchy",
    "diagram-origin",
    "diagram-direct",
    "diagram-recursive",
    "diagram-feeder",
    "diagram-supply-chain",
    "diagram-progression",
    "categorical-strip",
    "categorical-swarm",
    "categorical-letters",
    "categorical-dodged",
    "categorical-means",
    "categorical-points",
    "categorical-counts",
    "diagram-lanes",
    "diagram-timeline",
    "diagram-nested",
    "diagram-gauge",
    "diagram-chain",
    "diagram-canvas",
    "diagram-net-injection",
    "diagram-sheet",
    "diagram-pipeline",
    "diagram-layers",
    "diagram-on-axes",
    "line-options",
    "chart-subtitle",
    "axes-default",
    "axes-hours",
    "axes-positions",
    "axes-whole-numbers",
    "axes-from-zero",
    "axes-unit-interval",
    "axes-log",
    "toolkit-panel",
    "toolkit-dates",
    "axes-long-names",
    "axes-quarters",
    "axes-date-text",
    "axes-percent",
    "axes-compact",
    "axes-format-string",
    "chart-shared-quiet",
    "chart-shared-busy",
    "preset-pweza",
    "preset-journal",
    "preset-lagoon",
    "preset-web",
    "folds-backtest",
    "heatmap-coverage",
    "backtest-winners",
    "dumbbell-extremes",
    "bar-rescaled",
    "forest-effects",
    "reliability-curves",
    "coverage-width-tradeoff",
    "slide-forecast",
    "slide-ridgeline",
    "slide-change",
)


def test_every_figure_a_guide_page_shows_is_written_and_every_table_too(tmp_path):
    _guide_figures.write_guide_figures(tmp_path / "guide")
    written = {path.name for path in (tmp_path / "guide").iterdir()}
    assert {f"{name}.svg" for name in REFERENCED} <= written
    assert {"table.html", "metrics.html"} <= written
    assert all((tmp_path / "guide" / f"{name}.svg").stat().st_size > 2000 for name in REFERENCED)


def test_the_coverage_data_has_the_columns_the_heatmap_uses():
    frame = _guide_figures.coverage_by_hour()
    assert {"model", "hour", "coverage"} <= set(frame.columns)
    assert frame["coverage"].between(0.7, 1.0).all()


def test_every_image_a_guide_page_names_is_a_figure_the_generator_writes():
    from pathlib import Path
    import re

    docs = Path(__file__).resolve().parents[2] / "docs"
    pages = [page for folder in ("guide", "charts", "examples", "diagrams") for page in (docs / folder).glob("*.md")]
    named = {name for page in pages for name in re.findall(r"_static/guide/([\w-]+)\.svg", page.read_text())}
    assert named <= set(REFERENCED)
