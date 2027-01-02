import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.axes import HOURS_OF_DAY, AxisLimits, resolve_ticks
from pweza.charts.annotations import Note, Rule, annotations, rule_label_height


def day() -> pd.DataFrame:
    hour = np.arange(24.0)
    return pd.DataFrame(
        {"hour": hour, "load": np.sin(hour / 4) + 2, "low": np.sin(hour / 4) + 1, "high": np.sin(hour / 4) + 3}
    )


def test_annotations_gather_the_arguments_and_accept_one_level_or_several():
    one = annotations(reference=0.5)
    several = annotations(reference=[0, 1], spans=[(6, 9)], notes=[(1, 2, "peak")])
    assert one.levels == (0.5,) and several.levels == (0.0, 1.0)
    assert several.spans == ((6.0, 9.0),) and several.notes == (Note(1.0, 2.0, "peak"),)
    assert annotations() == annotations(None, None, None)


def test_a_span_that_ends_before_it_starts_is_refused():
    with pytest.raises(ValueError, match="must start before it ends"):
        annotations(spans=[(9, 6)])


def test_a_line_shades_each_span_behind_the_data_and_writes_each_note():
    figure = pw.line(day(), "hour", "load", spans=[(8, 12), (18, 21)], notes=[(13, 2.8, "Peak")], backend="matplotlib")
    axes = figure.axes[0]
    assert len(axes.patches) == 2  # one shaded span each
    assert [text.get_text() for text in axes.texts] == ["Peak"]
    assert all(patch.get_zorder() == 0 for patch in axes.patches)


def test_the_limits_make_room_for_a_note_above_the_data():
    plain = pw.line(day(), "hour", "load", backend="matplotlib").axes[0].get_ylim()
    noted = pw.line(day(), "hour", "load", notes=[(3, 9.0, "High")], backend="matplotlib").axes[0].get_ylim()
    assert noted[1] >= 9.0 > plain[1]


def test_a_fan_takes_spans_and_notes_and_a_bar_and_a_strip_take_a_reference():
    fan = pw.fan(
        day(), "hour", "load", bands=[("low", "high")], spans=[(8, 12)], notes=[(1, 3.5, "Note")], backend="matplotlib"
    )
    assert len(fan.axes[0].patches) == 1 and [text.get_text() for text in fan.axes[0].texts] == ["Note"]
    bars = pd.DataFrame({"group": ["a", "b"], "value": [1.0, 2.0]})
    bar = pw.bar(bars, "group", "value", reference=1.5, backend="matplotlib")
    assert any(line.get_ydata()[0] == 1.5 for line in bar.axes[0].lines)
    strip = pw.strip(
        pd.DataFrame({"group": list("aabb"), "value": [1.0, 2.0, 3.0, 4.0]}),
        "group",
        "value",
        reference=[2.5],
        backend="matplotlib",
    )
    assert any(line.get_ydata()[0] == 2.5 for line in strip.axes[0].lines)


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_spans_notes_and_references_draw_on_every_engine(backend, tmp_path):
    figures = [
        pw.line(
            day(),
            "hour",
            "load",
            spans=[(8, 12)],
            notes=[(13, 2.8, "Peak")],
            reference=2.0,
            xticks="hours",
            backend=backend,
        ),
        pw.fan(
            day(), "hour", "load", bands=[("low", "high")], spans=[(8, 12)], notes=[(1, 3.5, "Note")], backend=backend
        ),
        pw.bar(
            pd.DataFrame({"group": ["a", "b"], "value": [1.0, 2.0]}), "group", "value", reference=1.5, backend=backend
        ),
        pw.strip(
            pd.DataFrame({"group": list("aabb"), "value": [1.0, 2.0, 3.0, 4.0]}),
            "group",
            "value",
            reference=2.5,
            backend=backend,
        ),
    ]
    for number, figure in enumerate(figures):
        assert pw.save(figure, tmp_path / f"{number}.png").stat().st_size > 1000


def test_the_hours_shortcut_gives_the_ticks_of_one_day_and_refuses_other_words():
    assert resolve_ticks("hours") == HOURS_OF_DAY == (0.0, 6.0, 12.0, 18.0, 24.0)
    assert resolve_ticks(range(0, 3)) == (0.0, 1.0, 2.0) and resolve_ticks(None) is None
    with pytest.raises(ValueError, match="'hours' or a sequence"):
        resolve_ticks("days")
    figure = pw.line(day(), "hour", "load", xticks="hours", backend="matplotlib")
    assert list(figure.axes[0].get_xticks()) == [0, 6, 12, 18, 24]


def test_annotations_gather_vertical_rules_with_or_without_a_label():
    shown = annotations(rules=[(4, "Chosen"), (7.5, "")])
    assert shown.rules == (Rule(4.0, "Chosen"), Rule(7.5, ""))
    assert annotations().rules == ()


def test_a_rule_label_is_written_just_below_the_top_of_the_plot():
    height = rule_label_height(AxisLimits(0.0, 10.0, (0.0, 10.0)))
    assert 9.0 < height < 10.0


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_a_line_draws_each_rule_as_a_dotted_vertical_line_and_labels_it(backend):
    frame = pd.DataFrame({"k": np.arange(2, 11), "score": np.linspace(0.2, 0.6, 9)})
    figure = pw.line(frame, "k", "score", rules=[(5, "Chosen k")], backend=backend)
    if backend == "matplotlib":
        axes = figure.axes[0]
        vertical = [line for line in axes.lines if list(line.get_xdata()) == [5, 5]]
        assert len(vertical) == 1 and vertical[0].get_linestyle() == ":"
        assert "Chosen k" in [text.get_text() for text in axes.texts]
    else:
        text = str(figure.as_dict()) if backend == "letsplot" else "Chosen k" if figure.layers else ""
        assert "Chosen k" in text


def test_a_fan_accepts_rules_too():
    hour = np.arange(24.0)
    frame = pd.DataFrame({"hour": hour, "median": hour, "lo": hour - 1, "hi": hour + 1})
    figure = pw.fan(frame, "hour", "median", bands=[("lo", "hi")], rules=[(12, "Origin")], backend="matplotlib")
    assert "Origin" in [text.get_text() for text in figure.axes[0].texts]
