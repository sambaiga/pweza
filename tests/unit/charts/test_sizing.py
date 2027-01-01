"""Tests of how the charts take their size, aspect and type from the style."""

import pandas as pd
import pytest

import pweza as pw
from pweza.errors import MissingColumnError
from pweza.style import DEFAULT_ASPECTS, OCEAN_STYLE

pytestmark = pytest.mark.unit


def first_tick_size(figure) -> float:
    return figure.axes[0].xaxis.get_ticklabels()[0].get_fontsize()


def test_an_aspect_can_be_changed_for_a_style_and_for_one_chart():
    frame = pd.DataFrame({"hour": range(10), "load": range(10)})
    squarer_style = OCEAN_STYLE.modified(aspects={**DEFAULT_ASPECTS, "line": 1.2})
    default = pw.line(frame, "hour", "load", size="half", backend="matplotlib").get_size_inches()
    squarer = pw.line(frame, "hour", "load", size="half", backend="matplotlib", style=squarer_style).get_size_inches()
    single = pw.line(frame, "hour", "load", size="half", backend="matplotlib", aspect=1.2).get_size_inches()
    assert squarer[1] > default[1]
    assert tuple(single) == pytest.approx(tuple(squarer))


def test_a_dumbbell_grows_with_its_rows():
    short = pd.DataFrame({"feeder": list("ab"), "before": [1, 2], "after": [2, 3]})
    long = pd.DataFrame({"feeder": list("abcdefghij"), "before": range(10), "after": range(1, 11)})
    heights = [
        pw.dumbbell(frame, "feeder", "before", "after", backend="matplotlib").get_size_inches()[1]
        for frame in (short, long)
    ]
    assert heights[1] > heights[0]


def test_type_on_a_phone_is_larger_than_on_a_page():
    frame = pd.DataFrame({"hour": range(10), "load": range(10)})
    page = first_tick_size(pw.line(frame, "hour", "load", size="half", backend="matplotlib"))
    phone = first_tick_size(pw.line(frame, "hour", "load", size="phone", backend="matplotlib"))
    assert phone == pytest.approx(page * 1.15)


@pytest.mark.parametrize("name", ["heatmap", "dumbbell"])
def test_a_missing_column_is_reported_by_name_before_the_height_is_computed(name):
    frame = pd.DataFrame({"a": ["x", "y"], "b": ["u", "v"], "v": [1, 2]})
    with pytest.raises(MissingColumnError, match="'nope'"):
        if name == "heatmap":
            pw.heatmap(frame, "nope", "b", "v", backend="matplotlib")
        else:
            pw.dumbbell(frame, "nope", "v", "v", backend="matplotlib")


def plot_area_aspect(path) -> float:
    """Width over height of the plotting area, read from the longest horizontal and vertical axis lines of a PNG."""
    import numpy as np
    from PIL import Image

    dark = np.asarray(Image.open(path).convert("L")) < 235
    return float(dark.sum(axis=1).max() / dark.sum(axis=0).max())


@pytest.mark.integration
@pytest.mark.parametrize(
    ("backend", "tolerance"), [("matplotlib", 0.02), ("letsplot", 0.06), ("plotnine", 0.15)], ids=str
)
@pytest.mark.parametrize("options", [{}, {"by": "series"}, {"by": "series", "title": "Title"}], ids=str)
def test_the_plotting_area_keeps_the_aspect_of_the_style_on_every_engine(backend, tolerance, options, tmp_path):
    hours = list(range(24))
    frame = pd.DataFrame(
        {"hour": hours * 2, "load": [2 + h / 24 for h in hours] * 2, "series": ["a"] * 24 + ["b"] * 24}
    )
    figure = pw.line(frame, "hour", "load", size="half", backend=backend, **options)
    measured = plot_area_aspect(pw.save(figure, tmp_path / "chart.png"))
    assert measured == pytest.approx(OCEAN_STYLE.aspect_of("line"), rel=tolerance)


def test_every_chart_fits_a_phone_screen_at_its_size_and_keeps_its_text_inside_the_figure():
    import numpy as np
    import pandas as pd

    import pweza as pw

    hour = np.arange(24.0)
    day = pd.DataFrame(
        {"hour": hour, "load": np.sin(hour / 4) + 2, "low": np.sin(hour / 4) + 1, "high": np.sin(hour / 4) + 3}
    )
    pairs = pd.DataFrame(
        {"a": list("xxyy"), "b": list("xyxy"), "p": [1.0, 0.01, 0.01, 1.0], "e": [0.0, -1.0, 1.0, 0.0]}
    )
    changes = pd.DataFrame({"model": ["Persistence", "Linear", "Proposed"], "change": [0.0, -0.1, -0.3]})
    samples = pd.DataFrame(
        {"v": np.r_[np.linspace(0, 1, 30), np.linspace(2, 3, 30)], "g": ["low"] * 30 + ["high"] * 30}
    )
    figures = {
        "line": pw.line(day, "hour", "load", size="phone", backend="matplotlib"),
        "fan": pw.fan(day, "hour", "load", bands=[("low", "high")], size="phone", backend="matplotlib"),
        "density": pw.density(samples, "v", by="g", size="phone", backend="matplotlib"),
        "change": pw.change_bars(changes, "model", "change", subject="Proposed", size="phone", backend="matplotlib"),
        "significance": pw.significance(pairs, "a", "b", "p", "e", size="phone", backend="matplotlib"),
    }
    for name, figure in figures.items():
        assert figure.get_size_inches()[0] == pytest.approx(3.90), name
        renderer = figure.canvas.get_renderer() if hasattr(figure.canvas, "get_renderer") else figure._get_renderer()
        figure.draw(renderer)
        window = figure.bbox
        for axes in figure.axes:
            for text in [
                *axes.texts,
                *axes.get_xticklabels(),
                *axes.get_yticklabels(),
                axes.xaxis.label,
                axes.yaxis.label,
            ]:
                if text.get_text() and text.get_visible():
                    box = text.get_window_extent(renderer)
                    assert box.x0 >= window.x0 - 1 and box.x1 <= window.x1 + 1, (name, text.get_text())


def test_a_subtitle_and_a_source_add_height_and_keep_the_plotting_area_shape():
    from pweza.sizes import panel

    plain = panel("half", OCEAN_STYLE, aspect=2.0)
    noted = panel("half", OCEAN_STYLE, aspect=2.0, subtitle=True, source=True)
    assert noted.height > plain.height
    assert noted.aspect == pytest.approx(plain.aspect)
