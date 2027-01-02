"""Helpers for a user's own matplotlib figures in the style of pweza: panels, axes, marks, time axes and a session.

Import it as ``from pweza import toolkit``. matplotlib is imported when a helper runs, never when pweza is imported.
The charts of pweza use the same rules, so a hand-made figure matches them.
"""

from pweza.axes import padded_limits
from pweza.labels import tex_safe
from pweza.toolkit.axis import despine, set_value_axis, tidy
from pweza.toolkit.marks import annotate_extremum, bold, fit_ticks, legend_below, reference_line
from pweza.toolkit.panels import golden_height, new_panel, panel_size
from pweza.toolkit.session import configure, styled, use_file_backend
from pweza.toolkit.timeaxes import date_axis, hour_axis, time_axis

__all__ = [
    "annotate_extremum",
    "bold",
    "configure",
    "date_axis",
    "despine",
    "fit_ticks",
    "golden_height",
    "hour_axis",
    "legend_below",
    "new_panel",
    "padded_limits",
    "panel_size",
    "reference_line",
    "set_value_axis",
    "styled",
    "tex_safe",
    "tidy",
    "time_axis",
    "use_file_backend",
]
