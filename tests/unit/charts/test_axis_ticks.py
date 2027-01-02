"""The tick options xticks and yticks of the line, the fan and the autocorrelation chart."""

from typing import Any

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.axes import AxisLimits, calendar_ticks, format_ticks, with_format, with_ticks

ENGINES = ["letsplot", "plotnine", "matplotlib"]
DAY = pd.DataFrame({"hour": np.arange(0.0, 24.0), "load": 30 + 10 * np.sin(np.arange(24) / 24 * 2 * np.pi)})
BAND = DAY.assign(low=DAY["load"] - 3, high=DAY["load"] + 3)
LAGS = pd.DataFrame({"lag": np.arange(0, 10), "acf": 0.8 ** np.arange(10)})


def test_ticks_asked_for_replace_the_chosen_ones_and_widen_the_limits_to_hold_them():
    widened = with_ticks(AxisLimits(0.0, 60.0, (0.0, 20.0, 40.0, 60.0)), [0, 25, 50, 75])
    assert widened == AxisLimits(0.0, 75.0, (0.0, 25.0, 50.0, 75.0))
    below = with_ticks(AxisLimits(10.0, 20.0, (10.0, 20.0)), [5, 15])
    assert (below.bottom, below.top) == (5.0, 20.0)


def test_no_ticks_asked_for_keeps_the_limits_and_an_empty_list_is_refused():
    chosen = AxisLimits(0.0, 1.0, (0.0, 1.0))
    assert with_ticks(chosen, None) is chosen
    with pytest.raises(ValueError, match="at least one position"):
        with_ticks(chosen, [])


def test_the_line_takes_vertical_ticks_on_the_matplotlib_engine():
    figure = pw.line(DAY, "hour", "load", yticks=[0, 25, 50], xticks=[0, 12, 24], backend="matplotlib")
    axes = figure.axes[0]
    assert list(axes.get_yticks()) == [0.0, 25.0, 50.0]
    assert list(axes.get_xticks()) == [0.0, 12.0, 24.0]
    assert axes.get_ylim()[0] <= 0.0 and axes.get_ylim()[1] >= 50.0


def test_the_line_takes_vertical_ticks_on_the_grammar_engines():
    specification = pw.line(DAY, "hour", "load", yticks=[0, 25, 50], backend="letsplot").as_dict()
    assert "[0.0, 25.0, 50.0]" in str(specification)


def test_the_fan_takes_vertical_and_horizontal_ticks():
    figure = pw.fan(
        BAND, "hour", "load", bands=[("low", "high")], xticks=range(0, 25, 6), yticks=[0, 20, 40], backend="matplotlib"
    )
    axes = figure.axes[0]
    assert list(axes.get_yticks()) == [0.0, 20.0, 40.0]
    assert list(axes.get_xticks()) == [0.0, 6.0, 12.0, 18.0, 24.0]


def test_the_autocorrelation_takes_vertical_and_horizontal_ticks():
    figure = pw.acf(LAGS, "lag", "acf", xticks=[0, 5, 9], yticks=[-0.5, 0.0, 1.0], backend="matplotlib")
    axes = figure.axes[0]
    assert list(axes.get_xticks()) == [0.0, 5.0, 9.0]
    assert list(axes.get_yticks()) == [-0.5, 0.0, 1.0]


@pytest.mark.parametrize("engine", ENGINES)
def test_every_engine_draws_the_line_with_chosen_ticks(engine, tmp_path):
    figure = pw.line(DAY, "hour", "load", xticks="hours", yticks=[20, 40], backend=engine)
    pw.save(figure, tmp_path / "ticks.png")
    assert (tmp_path / "ticks.png").stat().st_size > 2000


def test_the_old_name_of_the_horizontal_option_is_gone():
    old: dict[str, Any] = {"ticks": [0, 12]}
    with pytest.raises(TypeError, match="ticks"):
        pw.line(DAY, "hour", "load", backend="matplotlib", **old)


@pytest.mark.parametrize(
    ("ticks", "how", "expected"),
    [
        ([0, 0.25, 0.5], "percent", ("0 %", "25 %", "50 %")),
        ([0, 0.125], "percent", ("0 %", "12.5 %")),
        ([0, 1500, 3_000_000], "compact", ("0", "1.5k", "3M")),
        ([0, 500_000, 2_000_000_000], "compact", ("0", "500k", "2B")),
        ([250, 999], "compact", ("250", "999")),
        ([0, 2500, 1_000_000], "thousands", ("0", "2,500", "1,000,000")),
        ([0.5, 1.0], "thousands", ("0.5", "1.0")),
        ([5, 10], "{:.1f} kW", ("5.0 kW", "10.0 kW")),
        ([2023, 2024], None, ("2023", "2024")),
    ],
)
def test_ticks_are_written_in_a_named_format_or_by_a_format_string(ticks, how, expected):
    assert format_ticks(ticks, how) == expected


def test_a_format_that_is_neither_a_name_nor_a_format_string_is_refused():
    with pytest.raises(ValueError, match="percent, thousands, compact"):
        format_ticks([0, 1], "euros")


def test_with_format_keeps_the_limits_and_adds_the_text():
    limits = AxisLimits(0.0, 1.0, (0.0, 0.5, 1.0))
    formatted = with_format(limits, "percent")
    assert (formatted.bottom, formatted.top, formatted.ticks) == (0.0, 1.0, (0.0, 0.5, 1.0))
    assert formatted.labels == ("0 %", "50 %", "100 %")
    assert with_format(limits, None) is limits


def test_the_line_writes_its_vertical_and_horizontal_ticks_in_the_format_on_matplotlib():
    frame = pd.DataFrame({"x": np.arange(0, 5), "y": np.linspace(0.0, 1.0, 5)})
    figure = pw.line(frame, "x", "y", unit_interval=True, yformat="percent", xformat="{:.0f} h", backend="matplotlib")
    axes = figure.axes[0]
    assert [label.get_text() for label in axes.get_yticklabels()][:3] == ["0 %", "25 %", "50 %"]
    assert all(label.get_text().endswith(" h") for label in axes.get_xticklabels())


def test_the_line_passes_the_text_of_its_ticks_to_the_grammar_engines():
    frame = pd.DataFrame({"x": np.arange(0, 5), "y": np.linspace(0.0, 1.0, 5)})
    for engine in ("letsplot", "plotnine"):
        figure = pw.line(frame, "x", "y", unit_interval=True, yformat="percent", backend=engine)
        text = str(figure.as_dict()) if engine == "letsplot" else str(figure.scales)
        assert "50 %" in text


def test_the_fan_writes_its_ticks_in_the_format():
    figure = pw.fan(
        BAND,
        "hour",
        "load",
        bands=[("low", "high")],
        xticks="hours",
        xformat="{:.0f} h",
        yformat="{:.0f} kW",
        backend="matplotlib",
    )
    axes = figure.axes[0]
    assert axes.get_xticklabels()[1].get_text() == "6 h"
    assert all(label.get_text().endswith(" kW") for label in axes.get_yticklabels() if label.get_text())


def test_a_format_on_a_numeric_axis_without_ticks_chosen_still_labels_the_axis():
    frame = pd.DataFrame({"x": [0.5, 1.5, 2.5], "y": [1.0, 2.0, 3.0]})
    figure = pw.line(frame, "x", "y", xformat="{:.1f}", backend="matplotlib")
    assert all("." in label.get_text() for label in figure.axes[0].get_xticklabels() if label.get_text())


DATES = pd.Series(pd.date_range("2024-01-01", "2025-12-31"))


@pytest.mark.parametrize(
    ("step", "count", "first_text"),
    [("months", 24, "Jan 2024"), ("quarters", 8, "Jan 2024"), ("years", 2, "2024")],
)
def test_calendar_ticks_fall_on_the_start_of_each_period(step, count, first_text):
    ticks, text = calendar_ticks(DATES, step)
    assert (len(ticks), text[0]) == (count, first_text)
    assert all(tick.day == 1 for tick in ticks)


def test_calendar_ticks_start_at_the_first_boundary_inside_the_span():
    ticks, _ = calendar_ticks(pd.Series(pd.date_range("2024-01-15", "2024-05-20")), "months")
    assert [tick.month for tick in ticks] == [2, 3, 4, 5]


def test_calendar_ticks_take_a_strftime_text_and_choose_the_step_from_the_span():
    ticks, text = calendar_ticks(pd.Series(pd.date_range("2024-01-01", "2024-06-30")), None, "%b")
    assert text == ("Jan", "Feb", "Mar", "Apr", "May", "Jun") and len(ticks) == 6
    assert calendar_ticks(pd.Series(pd.date_range("2018-01-01", "2025-12-31")), None)[1][0] == "2018"


def test_calendar_ticks_refuse_an_unknown_step_and_an_empty_column():
    with pytest.raises(ValueError, match="months, quarters, years"):
        calendar_ticks(DATES, "weeks")
    with pytest.raises(ValueError, match="at least one date"):
        calendar_ticks(pd.Series([], dtype="datetime64[ns]"), "months")


@pytest.mark.parametrize("engine", ["matplotlib", "letsplot", "plotnine"])
def test_every_engine_draws_the_line_with_calendar_ticks(engine):
    frame = pd.DataFrame({"day": DATES, "demand": np.linspace(30.0, 50.0, len(DATES))})
    figure = pw.line(frame, "day", "demand", xticks="quarters", backend=engine)
    if engine == "matplotlib":
        assert [label.get_text() for label in figure.axes[0].get_xticklabels()][:2] == ["Jan 2024", "Apr 2024"]
    else:
        assert "Jul 2025" in str(figure.as_dict() if engine == "letsplot" else figure.scales)
