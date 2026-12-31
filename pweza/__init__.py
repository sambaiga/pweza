"""pweza: one standard for figures, tables and diagrams, drawn with lets-plot, plotnine or matplotlib."""

from importlib.metadata import PackageNotFoundError, version

__all__ = ["__version__"]

try:
    __version__ = version("pweza")
except PackageNotFoundError:  # running from a source tree that is not installed
    __version__ = "0+unknown"
