"""The charts: each is one function that takes a frame and column names and returns the engine's own figure."""

from pweza.charts.bar import bar
from pweza.charts.changebars import change_bars
from pweza.charts.density import density
from pweza.charts.diagnostics import coverage, pit_ecdf
from pweza.charts.dumbbell import dumbbell
from pweza.charts.fan import fan
from pweza.charts.heatmap import heatmap
from pweza.charts.line import line
from pweza.charts.ridgeline import ridgeline
from pweza.charts.significance import significance
from pweza.charts.strip import strip

__all__ = [
    "bar",
    "change_bars",
    "coverage",
    "density",
    "dumbbell",
    "fan",
    "heatmap",
    "line",
    "pit_ecdf",
    "ridgeline",
    "significance",
    "strip",
]
