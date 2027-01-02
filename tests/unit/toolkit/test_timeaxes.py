"""Tests of the hour, time and date axes."""

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza import toolkit as tk

pytestmark = pytest.mark.unit


@pytest.fixture(autouse=True)
def clean_state():
    pw.reset()
    tk.use_file_backend()
    yield
    pw.reset()


def test_the_hour_axis_reads_as_the_time_of_day_every_six_hours():
    _, axes = tk.new_panel()
    tk.hour_axis(axes)
    assert [label.get_text() for label in axes.get_xticklabels()] == ["00", "06", "12", "18", "24"]
    assert axes.get_xlim() == (0, 24) and axes.get_xlabel() == "Hour of day"
    tk.hour_axis(axes, label=None)


def test_the_time_axis_labels_a_day_of_timestamps_by_the_hour():
    times = pd.Series(pd.date_range("2024-03-01", periods=48, freq="30min"))
    _, axes = tk.new_panel()
    axes.plot(times, np.arange(48))
    tk.time_axis(axes, times)
    axes.figure.canvas.draw()
    assert [label.get_text() for label in axes.get_xticklabels() if label.get_text()][:3] == ["00", "06", "12"]


@pytest.mark.parametrize(("step", "count"), [("years", 3), ("quarters", 9), ("months", 25)])
def test_the_date_axis_has_a_tick_at_the_start_of_each_period(step, count):
    days = pd.date_range("2022-01-01", "2024-01-01")
    _, axes = tk.new_panel()
    axes.plot(days, np.arange(len(days)))
    tk.date_axis(axes, step)
    axes.figure.canvas.draw()
    import matplotlib.dates as mdates

    low, high = mdates.date2num(days[0]), mdates.date2num(days[-1])
    assert len([tick for tick in axes.xaxis.get_major_locator()() if low <= tick <= high]) == count


def test_the_date_axis_refuses_an_unknown_step():
    _, axes = tk.new_panel()
    with pytest.raises(ValueError, match="months, quarters, years"):
        tk.date_axis(axes, "weeks")
