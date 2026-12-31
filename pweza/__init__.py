"""pweza: one standard for figures, tables and diagrams, drawn with lets-plot, plotnine or matplotlib."""

from importlib.metadata import PackageNotFoundError, version
from typing import Any

from pweza.charts import bar, dumbbell, heatmap, line, strip
from pweza.export import save
from pweza.palette import BOOK, PWEZA, Palette
from pweza.settings import current_backend, current_style, reset, use, using
from pweza.sizes import figure_size
from pweza.style import Style, preset

__all__ = [
    "BOOK",
    "PWEZA",
    "Palette",
    "Style",
    "__version__",
    "bar",
    "current_backend",
    "current_style",
    "dumbbell",
    "figure_size",
    "heatmap",
    "line",
    "metrics",
    "preset",
    "reset",
    "save",
    "strip",
    "table",
    "use",
    "using",
]

try:
    __version__ = version("pweza")
except PackageNotFoundError:  # running from a source tree that is not installed
    __version__ = "0+unknown"


def __getattr__(name: str) -> Any:
    """Load the table functions on first use, so that importing pweza never needs Great Tables.

    Args:
        name: The attribute asked for.

    Returns:
        ``pweza.tables.table`` or ``pweza.tables.metrics``.

    Raises:
        AttributeError: For any other name.
    """
    if name in ("table", "metrics"):
        from pweza import tables

        return getattr(tables, name)
    raise AttributeError(f"module 'pweza' has no attribute {name!r}")
