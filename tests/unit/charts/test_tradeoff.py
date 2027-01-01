import pandas as pd
import pytest

import pweza as pw
from pweza.errors import MissingColumnError


def intervals() -> pd.DataFrame:
    rows = [
        (head, level, min(level + shift, 0.99), width * level)
        for head, shift, width in (("a", -0.04, 1.0), ("b", 0.0, 0.8))
        for level in (0.8, 0.9, 0.98)
    ]
    return pd.DataFrame(rows, columns=["head", "level", "coverage", "width"])


def test_every_nominal_level_gets_a_dotted_line_named_by_its_level():
    figure = pw.coverage_width(intervals(), "width", "coverage", "level", "head", backend="matplotlib")
    axes = figure.axes[0]
    assert [text.get_text() for text in axes.texts] == ["80%", "90%", "98%"]
    assert sorted(line.get_ydata()[0] for line in axes.lines if line.get_linestyle() == ":") == [0.8, 0.9, 0.98]


def test_the_vertical_axis_never_passes_full_coverage_and_the_horizontal_starts_at_zero():
    figure = pw.coverage_width(intervals(), "width", "coverage", "level", "head", backend="matplotlib")
    axes = figure.axes[0]
    assert axes.get_ylim()[1] <= 1.0 and axes.get_xlim()[0] == 0.0


def test_methods_are_joined_in_order_of_level_and_named_in_the_legend():
    figure = pw.coverage_width(
        intervals().sample(frac=1.0, random_state=2), "width", "coverage", "level", "head", backend="matplotlib"
    )
    axes = figure.axes[0]
    joined = [line for line in axes.lines if line.get_linestyle() != ":"]
    assert len(joined) == 2 and all(pd.Series(line.get_xdata()).is_monotonic_increasing for line in joined)
    assert [text.get_text() for text in axes.get_legend().get_texts()] == [
        "B",
        "A",
    ]  # in order of first appearance, which the shuffle changed


def test_a_coverage_or_level_outside_zero_to_one_and_a_missing_column_are_refused():
    with pytest.raises(ValueError, match="'coverage' must lie"):
        pw.coverage_width(intervals().assign(coverage=90.0), "width", "coverage", "level", "head", backend="matplotlib")
    with pytest.raises(ValueError, match="'level' must lie"):
        pw.coverage_width(intervals().assign(level=90.0), "width", "coverage", "level", "head", backend="matplotlib")
    with pytest.raises(MissingColumnError):
        pw.coverage_width(intervals(), "width", "coverage", "level", "nothing", backend="matplotlib")


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_it_draws_on_every_engine(backend, tmp_path):
    figure = pw.coverage_width(intervals(), "width", "coverage", "level", "head", size="phone", backend=backend)
    assert pw.save(figure, tmp_path / "tradeoff.png").stat().st_size > 1000
