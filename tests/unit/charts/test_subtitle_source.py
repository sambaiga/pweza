"""Tests of the subtitle and the source line that every chart can carry."""

import inspect

import pandas as pd
import pytest

import pweza as pw
import pweza.charts as charts

pytestmark = pytest.mark.unit

FRAME = pd.DataFrame({"hour": range(10), "load": range(10)})
NOTES = {"subtitle": "Hourly load of one feeder", "source": "Simulated feeder"}


@pytest.mark.parametrize("name", charts.__all__)
def test_every_chart_takes_a_subtitle_and_a_source(name):
    parameters = inspect.signature(getattr(charts, name)).parameters
    assert {"subtitle", "source"} <= set(parameters)


def test_lets_plot_writes_the_subtitle_and_the_source_as_caption():
    specification = pw.line(
        FRAME, "hour", "load", backend="letsplot", subtitle=NOTES["subtitle"], source=NOTES["source"]
    ).as_dict()
    assert specification["ggtitle"]["subtitle"] == NOTES["subtitle"]
    assert specification["caption"]["text"] == "Source: Simulated feeder"


def test_plotnine_writes_the_subtitle_and_the_source_as_caption():
    labels = pw.line(
        FRAME, "hour", "load", backend="plotnine", subtitle=NOTES["subtitle"], source=NOTES["source"]
    ).labels
    assert labels.subtitle == NOTES["subtitle"]
    assert labels.caption == "Source: Simulated feeder"


def test_matplotlib_writes_the_subtitle_and_the_source():
    figure = pw.line(FRAME, "hour", "load", backend="matplotlib", subtitle=NOTES["subtitle"], source=NOTES["source"])
    texts = [text.get_text() for text in figure.axes[0].texts] + [text.get_text() for text in figure.texts]
    assert NOTES["subtitle"] in texts and "Source: Simulated feeder" in texts


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_a_figure_without_notes_is_unchanged(backend):
    plain = pw.line(FRAME, "hour", "load", backend=backend)
    noted = pw.line(FRAME, "hour", "load", backend=backend, subtitle=NOTES["subtitle"], source=NOTES["source"])
    if backend == "matplotlib":
        assert noted.get_size_inches()[1] > plain.get_size_inches()[1]
    else:
        assert noted != plain


def test_a_dark_legend_has_the_dark_background():
    from pweza.style import NIGHT_STYLE

    frame = FRAME.assign(series=["a", "b"] * 5)
    theme = pw.line(frame, "hour", "load", by="series", backend="letsplot", style="night").as_dict()["theme"]
    assert theme["legend_background"]["fill"] == NIGHT_STYLE.palette.background
