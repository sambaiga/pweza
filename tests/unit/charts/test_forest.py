import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.errors import MissingColumnError


def effects() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "head": ["better", "worse", "unclear"],
            "effect": [-5.0, 4.0, 0.5],
            "low": [-7.0, 2.0, -1.0],
            "high": [-3.0, 6.0, 2.0],
            "noise": [1.0, np.nan, 1.5],
        }
    )


def test_rows_are_sorted_by_estimate_and_named_on_the_axis():
    figure = pw.forest(effects(), "head", "effect", "low", "high", backend="matplotlib")
    assert [label.get_text() for label in figure.axes[0].get_yticklabels()][::-1] == ["Worse", "Unclear", "Better"]


def test_an_interval_clear_of_the_reference_takes_the_colour_of_its_side_and_a_crossing_one_is_grey():
    from matplotlib.colors import to_rgba

    style = pw.preset("ocean")
    figure = pw.forest(effects(), "head", "effect", "low", "high", sort=False, backend="matplotlib")
    found = [tuple(np.round(rgba, 3)) for rgba in figure.axes[0].collections[-1].get_facecolors()]
    palette = style.palette
    expected = [palette.subject, palette.highlight, palette.grey_dark]
    assert found == [tuple(np.round(to_rgba(colour), 3)) for colour in expected]


def test_a_score_that_should_be_large_swaps_which_side_is_better():
    from matplotlib.colors import to_rgba

    palette = pw.preset("ocean").palette
    figure = pw.forest(
        effects(), "head", "effect", "low", "high", sort=False, lower_is_better=False, backend="matplotlib"
    )
    found = [tuple(np.round(rgba, 3)) for rgba in figure.axes[0].collections[-1].get_facecolors()]
    assert found[0] == tuple(np.round(to_rgba(palette.highlight), 3))


def test_the_noise_bars_are_drawn_only_for_rows_that_have_one():
    with_bars = pw.forest(effects(), "head", "effect", "low", "high", noise="noise", backend="matplotlib")
    without = pw.forest(effects(), "head", "effect", "low", "high", backend="matplotlib")
    assert len(with_bars.axes[0].lines) - len(without.axes[0].lines) == 2  # the third row has no bar


def test_an_interval_with_low_above_high_and_a_missing_column_are_refused():
    with pytest.raises(ValueError, match="above"):
        pw.forest(effects().assign(low=10.0), "head", "effect", "low", "high", backend="matplotlib")
    with pytest.raises(MissingColumnError):
        pw.forest(effects(), "head", "effect", "low", "nothing", backend="matplotlib")


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_it_draws_on_every_engine(backend, tmp_path):
    figure = pw.forest(effects(), "head", "effect", "low", "high", noise="noise", size="phone", backend=backend)
    assert pw.save(figure, tmp_path / "forest.png").stat().st_size > 1000


def quoted_life():
    return pd.DataFrame(
        {
            "prior": ["Flat", "Weak", "Fleet"],
            "life": [1750.0, 1880.0, 1930.0],
            "low": [1180.0, 1520.0, 1700.0],
            "high": [2620.0, 2350.0, 2190.0],
        }
    )


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_plain_quantities_draw_on_every_engine(backend, tmp_path):
    figure = pw.forest(
        quoted_life(),
        "prior",
        "life",
        "low",
        "high",
        change=False,
        reference=1500.0,
        sort=False,
        decimals=0,
        backend=backend,
    )
    pw.save(figure, tmp_path / "plain.png")
    assert (tmp_path / "plain.png").stat().st_size > 1000


def test_plain_quantities_are_one_colour_unsigned_and_have_no_side_names():
    figure = pw.forest(
        quoted_life(),
        "prior",
        "life",
        "low",
        "high",
        change=False,
        reference=1500.0,
        sort=False,
        decimals=0,
        backend="matplotlib",
    )
    axes = figure.axes[0]
    palette = pw.preset("ocean").palette
    from matplotlib.colors import to_rgba

    found = {tuple(np.round(rgba, 3)) for rgba in axes.collections[-1].get_facecolors()}
    assert found == {tuple(np.round(to_rgba(palette.subject), 3))}
    texts = [text.get_text() for text in axes.texts]
    assert texts == ["1750", "1880", "1930"]
    assert [label.get_text() for label in axes.get_yticklabels()] == ["Flat", "Weak", "Fleet"]


def test_plain_quantities_need_no_reference_but_changes_and_noise_do():
    args = (quoted_life(), "prior", "life", "low", "high")
    none = pw.forest(*args, change=False, reference=None, backend="matplotlib")
    given = pw.forest(*args, change=False, reference=1500.0, backend="matplotlib")
    assert len(given.axes[0].collections) - len(none.axes[0].collections) == 1  # the dotted level
    with pytest.raises(ValueError, match="reference"):
        pw.forest(
            quoted_life().assign(noise=1.0), "prior", "life", "low", "high", change=False, reference=None, noise="noise"
        )


def test_changes_without_a_reference_are_refused():
    with pytest.raises(ValueError, match="reference"):
        pw.forest(quoted_life(), "prior", "life", "low", "high", reference=None, backend="matplotlib")
