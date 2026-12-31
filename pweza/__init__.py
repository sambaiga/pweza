"""pweza: one standard for figures, tables and diagrams, drawn with lets-plot, plotnine or matplotlib."""

from importlib.metadata import PackageNotFoundError, version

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
    "current_backend",
    "current_style",
    "figure_size",
    "preset",
    "reset",
    "use",
    "using",
]

try:
    __version__ = version("pweza")
except PackageNotFoundError:  # running from a source tree that is not installed
    __version__ = "0+unknown"
