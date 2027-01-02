import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.charts.fan import band_fills, make_brackets
from pweza.colour import lightness
from pweza.errors import MissingColumnError, UnsupportedFeatureError
from pweza.palette import OCEAN


def forecast() -> pd.DataFrame:
    hour = np.arange(0.0, 24.0)
    median = 30 - 10 * np.exp(-(((hour - 12) / 4) ** 2))
    spread = np.where((hour > 8) & (hour < 16), 6.0, 2.0)
    return pd.DataFrame(
        {
            "hour": hour,
            "median": median,
            "low": median - spread,
            "high": median + spread,
            "inner_low": median - spread / 2,
            "inner_high": median + spread / 2,
            "observed": median + 1.0,
        }
    )


BANDS = [("low", "high"), ("inner_low", "inner_high")]


def test_the_bands_deepen_from_the_outermost_to_the_innermost():
    fills = band_fills(OCEAN, "#0369A1", 4)
    lightnesses = [lightness(fill) for fill in fills]
    assert lightnesses == sorted(lightnesses, reverse=True)
    assert len(set(fills)) == 4 and len(band_fills(OCEAN, "#0369A1", 1)) == 1


def test_a_bracket_reports_the_width_of_the_outer_band_at_the_nearest_row():
    brackets = make_brackets(forecast(), "hour", ("low", "high"), [12.2, 2.0], "kW")
    assert [bracket.at for bracket in brackets] == [12.0, 2.0]
    assert [bracket.text for bracket in brackets] == ["Width 12.0 kW", "Width 4.0 kW"]
    assert make_brackets(forecast(), "hour", ("low", "high"), [2.0], "")[0].text == "Width 4.0"


def test_one_band_collection_is_drawn_for_each_band_and_the_median_is_the_heavy_line():
    figure = pw.fan(forecast(), "hour", "median", bands=BANDS, backend="matplotlib")
    axes = figure.axes[0]
    assert len(axes.collections) == 2
    style = pw.preset("ocean")
    assert axes.lines[0].get_linewidth() == pytest.approx(style.subject_width)


def test_observations_brackets_and_reference_are_drawn_when_asked_for():
    figure = pw.fan(
        forecast(),
        "hour",
        "median",
        bands=BANDS,
        observed="observed",
        widths_at=[12],
        unit="kW",
        reference=0,
        xticks=range(0, 25, 6),
        backend="matplotlib",
    )
    axes = figure.axes[0]
    assert [text.get_text() for text in axes.texts] == ["Width 12.0 kW"]
    assert list(axes.get_xticks()) == [0, 6, 12, 18, 24]
    assert any(line.get_marker() == "o" for line in axes.lines)
    assert axes.get_ylim()[1] > 36  # room above the ruler for its label


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_the_fan_draws_on_every_engine(backend, tmp_path):
    figure = pw.fan(
        forecast(), "hour", "median", bands=BANDS, observed="observed", widths_at=[4, 12], unit="kW", backend=backend
    )
    assert pw.save(figure, tmp_path / "fan.png").stat().st_size > 1000


def test_a_fan_needs_a_band_and_known_columns():
    with pytest.raises(UnsupportedFeatureError, match="at least one band"):
        pw.fan(forecast(), "hour", "median", bands=[], backend="matplotlib")
    with pytest.raises(MissingColumnError, match="'nope'"):
        pw.fan(forecast(), "hour", "median", bands=[("low", "nope")], backend="matplotlib")


def test_a_ruler_outside_the_data_is_refused_and_not_drawn_at_the_nearest_end():
    with pytest.raises(ValueError, match=r"widths_at \[99\] lie outside the data"):
        pw.fan(forecast(), "hour", "median", bands=BANDS, widths_at=[99], backend="matplotlib")
