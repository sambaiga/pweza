"""pweza: one standard for figures, tables and diagrams, drawn with lets-plot, plotnine or matplotlib.

The package is layered, lowest first: ``colour`` (pure numpy), ``palette`` and ``typefaces``, ``style``, ``sizes``,
``labels`` and ``axes``, ``settings``, ``engines``, ``export``, then ``charts``, ``tables`` and ``diagrams``. An import
never points up the list; ``make layers`` checks it.
"""

from importlib.metadata import PackageNotFoundError, version
from typing import Any

from pweza.axes import shared_limits
from pweza.charts import (
    acf,
    bar,
    change_bars,
    contour,
    coverage,
    coverage_width,
    density,
    dumbbell,
    fan,
    folds,
    forest,
    heatmap,
    histogram,
    intervals,
    line,
    pit_ecdf,
    rank_lines,
    ranking,
    reliability,
    ridgeline,
    scatter,
    significance,
    strip,
    value_curves,
    waterfall,
)
from pweza.export import save
from pweza.palette import LAGOON, NIGHT, OCEAN, PWEZA, Palette
from pweza.settings import current_backend, current_style, reset, use, using
from pweza.sizes import figure_size
from pweza.style import Style, preset

__all__ = [
    "LAGOON",
    "NIGHT",
    "OCEAN",
    "PWEZA",
    "Palette",
    "Style",
    "__version__",
    "acf",
    "bar",
    "canvas",
    "chain",
    "change_bars",
    "checklist",
    "compose",
    "contour",
    "contrast",
    "coverage",
    "coverage_width",
    "current_backend",
    "current_style",
    "cutoff",
    "density",
    "dumbbell",
    "fan",
    "figure_size",
    "flow",
    "flowchart",
    "folds",
    "forest",
    "gauge",
    "heatmap",
    "histogram",
    "intervals",
    "lanes",
    "line",
    "metrics",
    "nested",
    "network",
    "overlap",
    "pit_ecdf",
    "preset",
    "procedure",
    "progression",
    "rank_lines",
    "ranking",
    "reliability",
    "reset",
    "ridgeline",
    "rollout",
    "routes",
    "save",
    "scatter",
    "shared_limits",
    "significance",
    "stack",
    "strip",
    "table",
    "timeline",
    "tree",
    "use",
    "using",
    "value_curves",
    "waterfall",
]

try:
    __version__ = version("pweza")
except PackageNotFoundError:  # running from a source tree that is not installed
    __version__ = "0+unknown"


def __getattr__(name: str) -> Any:
    """Load the table and diagram functions on first use, so importing pweza needs neither Great Tables nor matplotlib.

    Args:
        name: The attribute asked for.

    Returns:
        the table function, or the diagram function, of that name.

    Raises:
        AttributeError: For any other name.
    """
    if name == "toolkit":
        import importlib

        return importlib.import_module("pweza.toolkit")
    if name in ("table", "metrics"):
        from pweza import tables

        return getattr(tables, name)
    if name in (
        "canvas",
        "chain",
        "compose",
        "checklist",
        "contrast",
        "coverage",
        "flow",
        "flowchart",
        "gauge",
        "progression",
        "cutoff",
        "lanes",
        "nested",
        "network",
        "overlap",
        "pit_ecdf",
        "procedure",
        "stack",
        "rollout",
        "routes",
        "timeline",
        "tree",
    ):
        from pweza import diagrams

        return getattr(diagrams, name)
    raise AttributeError(f"module 'pweza' has no attribute {name!r}")
