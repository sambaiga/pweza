"""The charts: each is one function that takes a frame and column names and returns the engine's own figure."""

from pweza.charts.autocorrelation import acf
from pweza.charts.bar import bar
from pweza.charts.changebars import change_bars
from pweza.charts.contour import contour
from pweza.charts.density import density
from pweza.charts.diagnostics import coverage, pit_ecdf
from pweza.charts.dumbbell import dumbbell
from pweza.charts.fan import fan
from pweza.charts.folds import folds
from pweza.charts.forest import forest
from pweza.charts.heatmap import heatmap
from pweza.charts.histogram import histogram
from pweza.charts.intervals import intervals
from pweza.charts.line import line
from pweza.charts.ranking import ranking
from pweza.charts.ranks import rank_lines
from pweza.charts.reliability import reliability
from pweza.charts.ridgeline import ridgeline
from pweza.charts.scatter import scatter
from pweza.charts.significance import significance
from pweza.charts.strip import strip
from pweza.charts.tradeoff import coverage_width
from pweza.charts.value import value_curves
from pweza.charts.waterfall import waterfall

__all__ = [
    "acf",
    "bar",
    "change_bars",
    "contour",
    "coverage",
    "coverage_width",
    "density",
    "dumbbell",
    "fan",
    "folds",
    "forest",
    "heatmap",
    "histogram",
    "intervals",
    "line",
    "pit_ecdf",
    "rank_lines",
    "ranking",
    "reliability",
    "ridgeline",
    "scatter",
    "significance",
    "strip",
    "value_curves",
    "waterfall",
]
