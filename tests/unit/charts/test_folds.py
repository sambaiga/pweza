import pandas as pd
import pytest

import pweza as pw
from pweza.charts.folds import time_ticks, window_colours


def windows() -> pd.DataFrame:
    rows = []
    for fold in (1, 2, 3):
        cut = pd.Timestamp("2023-01-01") + pd.Timedelta(days=90 * fold)
        rows += [
            (fold, "train", pd.Timestamp("2022-01-01"), cut),
            (fold, "validation", cut, cut + pd.Timedelta(days=30)),
            (fold, "test", cut + pd.Timedelta(days=30), cut + pd.Timedelta(days=60)),
        ]
    return pd.DataFrame(rows, columns=["fold", "part", "start", "end"])


def test_each_window_is_one_bar_and_the_first_fold_is_on_top():
    figure = pw.folds(windows(), "fold", "part", "start", "end", backend="matplotlib")
    axes = figure.axes[0]
    assert len(axes.patches) == 9
    assert [label.get_text() for label in axes.get_yticklabels()] == ["1", "2", "3"]
    assert axes.get_yticks()[0] > axes.get_yticks()[-1]  # fold 1 sits highest


def test_a_bar_starts_at_the_start_of_its_window_and_is_as_long_as_the_window():
    figure = pw.folds(windows(), "fold", "part", "start", "end", backend="matplotlib")
    bar = figure.axes[0].patches[0]  # the train window of fold 1
    assert bar.get_width() == pytest.approx(455.0)  # 1 January 2022 to 1 April 2023
    assert bar.get_x() == pytest.approx((pd.Timestamp("2022-01-01") - pd.Timestamp(0)).days)


def test_the_windows_take_grey_first_the_subject_last_and_supporting_colours_between():
    from pweza.charts.preparation import prepare

    setup = prepare(
        pd.DataFrame({"a": [1]}), {}, title=None, xlabel="", ylabel="", default_horizontal="", default_vertical="",
        size="column", backend="matplotlib", style=None,
    )  # fmt: skip
    palette = setup.style.palette
    assert window_colours(setup, 3) == [palette.grey, palette.support, palette.subject]
    assert window_colours(setup, 2) == [palette.grey, palette.subject]
    assert window_colours(setup, 1) == [palette.subject]


def test_time_ticks_are_quarterly_for_a_short_span_half_yearly_for_a_longer_one_and_yearly_beyond():
    short = time_ticks("2024-01-01", "2024-08-31")[1]
    middle = time_ticks("2024-01-01", "2025-03-31")[1]
    long = time_ticks("2022-01-01", "2024-06-30")[1]
    assert short == ["Jan 2024", "Apr 2024", "Jul 2024"]
    assert middle == ["Jan 2024", "Jul 2024", "Jan 2025"]
    assert long == ["Jan 2022", "Jan 2023", "Jan 2024"]


def test_a_window_that_ends_before_it_starts_and_a_wrong_number_of_colours_are_refused():
    with pytest.raises(ValueError, match="before"):
        pw.folds(windows().assign(end=pd.Timestamp("2000-01-01")), "fold", "part", "start", "end", backend="matplotlib")
    with pytest.raises(ValueError, match="3 windows need 3 colours"):
        pw.folds(windows(), "fold", "part", "start", "end", colours=["#000000"], backend="matplotlib")


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_it_draws_on_every_engine(backend, tmp_path):
    figure = pw.folds(windows(), "fold", "part", "start", "end", size="phone", backend=backend)
    assert pw.save(figure, tmp_path / "folds.png").stat().st_size > 1000
