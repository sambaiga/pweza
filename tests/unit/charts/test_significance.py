import pandas as pd
import pytest

import pweza as pw
from pweza.charts.significance import BETTER, UNDECIDED, WORSE, p_text, verdict
from pweza.colour import tint
from pweza.errors import MissingColumnError

SCORES = {"a": 0.10, "b": 0.30, "c": 0.11}
P_VALUES = {("a", "b"): 0.0001, ("a", "c"): 0.6, ("b", "c"): 0.01}


def pairs() -> pd.DataFrame:
    rows = []
    for first in SCORES:
        for second in SCORES:
            p = 1.0 if first == second else P_VALUES.get((first, second), P_VALUES.get((second, first)))
            rows.append((first, second, p, SCORES[first] - SCORES[second]))
    return pd.DataFrame(rows, columns=["method", "other", "p", "effect"])


@pytest.mark.parametrize(
    ("p_value", "effect", "lower_is_better", "expected"),
    [
        (0.01, -1.0, True, BETTER),
        (0.01, 1.0, True, WORSE),
        (0.01, 1.0, False, BETTER),
        (0.20, -1.0, True, UNDECIDED),
        (0.05, -1.0, True, UNDECIDED),  # the level itself is not significant
        (0.01, 0.0, True, UNDECIDED),
    ],
)
def test_the_verdict_follows_the_sign_of_the_effect_and_the_direction_of_the_score(
    p_value, effect, lower_is_better, expected
):
    assert verdict(p_value, effect, 0.05, lower_is_better) == expected


def test_a_small_p_value_is_printed_as_a_bound():
    assert p_text(0.0234) == "0.023" and p_text(0.0004) == "<0.001" and p_text(1.0) == "1.000"


def test_each_tile_is_coloured_by_its_verdict_and_the_diagonal_is_empty():
    figure = pw.significance(pairs(), "method", "other", "p", "effect", backend="matplotlib")
    axes = figure.axes[0]
    palette = pw.preset("ocean").palette
    from matplotlib.colors import to_hex

    fills = [to_hex(patch.get_facecolor()).upper() for patch in axes.patches]
    assert fills[1] == tint(palette.subject, 0.55).upper()  # a against b: a is better and significant
    assert fills[3] == tint(palette.highlight, 0.55).upper()  # b against a: the same pair from the other side
    assert fills[2] == tint(palette.grey, 0.0).upper()  # a against c: no difference
    assert fills[0] == palette.background.upper()
    texts = [text.get_text() for text in axes.texts]
    assert texts[0] == "" and texts[1] == "<0.001" and texts[2] == "0.600"


def test_a_score_where_higher_is_better_reverses_the_colours():
    figure = pw.significance(pairs(), "method", "other", "p", "effect", lower_is_better=False, backend="matplotlib")
    palette = pw.preset("ocean").palette
    from matplotlib.colors import to_hex

    assert to_hex(figure.axes[0].patches[1].get_facecolor()).upper() == tint(palette.highlight, 0.55).upper()


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_the_matrix_draws_on_every_engine(backend, tmp_path):
    figure = pw.significance(pairs(), "method", "other", "p", "effect", backend=backend)
    assert pw.save(figure, tmp_path / "matrix.png").stat().st_size > 1000


def test_a_level_outside_zero_and_one_and_a_missing_column_are_refused():
    with pytest.raises(ValueError, match="between 0 and 1"):
        pw.significance(pairs(), "method", "other", "p", "effect", level=1.5, backend="matplotlib")
    with pytest.raises(MissingColumnError, match="'nope'"):
        pw.significance(pairs(), "method", "other", "nope", "effect", backend="matplotlib")


def test_a_missing_p_value_is_printed_as_not_available_and_is_undecided():
    frame = pairs().assign(p=[1.0, float("nan"), 0.6, 0.0001, 1.0, 0.01, 0.6, 0.01, 1.0])
    figure = pw.significance(frame, "method", "other", "p", "effect", backend="matplotlib")
    assert "n/a" in [text.get_text() for text in figure.axes[0].texts]
    assert p_text(float("nan")) == "n/a" and verdict(float("nan"), -1.0, 0.05, True) == UNDECIDED
