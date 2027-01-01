"""Tests of the rank chart and of the ranks it draws."""

import _gallery
import pandas as pd
import pytest

import pweza as pw
from pweza.errors import MissingColumnError, UnsupportedFeatureError
from pweza.summaries import rank_by_condition

pytestmark = pytest.mark.unit

SCORES = pd.DataFrame(
    {
        "window": ["a", "a", "a", "b", "b", "b"],
        "model": ["x", "y", "z"] * 2,
        "error": [3.0, 1.0, 2.0, 1.0, 2.0, 3.0],
    }
)


def test_the_best_score_is_rank_one_inside_each_condition():
    ranks = rank_by_condition(SCORES, "window", "model", "error")
    assert ranks["rank"].tolist() == [3, 1, 2, 1, 2, 3]


def test_a_higher_score_can_be_the_better_one():
    ranks = rank_by_condition(SCORES, "window", "model", "error", lower_is_better=False)
    assert ranks["rank"].tolist() == [1, 3, 2, 3, 2, 1]


def test_a_tie_is_broken_by_the_order_of_the_rows():
    tied = pd.DataFrame({"c": ["a", "a"], "m": ["x", "y"], "s": [1.0, 1.0]})
    assert rank_by_condition(tied, "c", "m", "s")["rank"].tolist() == [1, 2]


def test_ranking_needs_its_columns():
    with pytest.raises(MissingColumnError):
        rank_by_condition(SCORES, "window", "model", "missing")


def test_the_numbers_quoted_on_the_page_hold_for_the_gallery_ranks():
    ranks = _gallery.window_ranks().query("model == 'CatBoost'").set_index("window")["rank"]
    assert ranks.to_dict() == {"Test 1": 2, "Test 2": 2, "Expanding": 1, "Rolling": 1}


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_the_chart_draws_on_every_engine(backend):
    ranks = rank_by_condition(SCORES, "window", "model", "error")
    assert pw.rank_lines(ranks, "window", "model", "rank", subject="y", backend=backend) is not None


def test_matplotlib_puts_rank_one_on_top_and_names_the_items_by_their_last_rank():
    ranks = rank_by_condition(SCORES, "window", "model", "error")
    axes = pw.rank_lines(ranks, "window", "model", "rank", backend="matplotlib").axes[0]
    bottom, top = axes.get_ylim()
    assert bottom > top
    names = [text.get_text() for text in sorted(axes.texts, key=lambda text: text.get_position()[1])]
    assert names == ["x", "y", "z"]


def test_many_items_label_only_the_first_rank_and_every_fifth():
    many = pd.DataFrame({"c": ["a"] * 12 + ["b"] * 12, "m": [str(i) for i in range(12)] * 2, "s": list(range(12)) * 2})
    ranks = rank_by_condition(many, "c", "m", "s")
    axes = pw.rank_lines(ranks, "c", "m", "rank", backend="matplotlib").axes[0]
    assert list(axes.get_yticks()) == [1, 5, 10]


def test_refusals():
    ranks = rank_by_condition(SCORES, "window", "model", "error")
    with pytest.raises(UnsupportedFeatureError, match="every condition"):
        pw.rank_lines(ranks.iloc[:-1], "window", "model", "rank")
    with pytest.raises(UnsupportedFeatureError, match="subject"):
        pw.rank_lines(ranks, "window", "model", "rank", subject="nobody")
    with pytest.raises(ValueError, match="two conditions"):
        pw.rank_lines(ranks[ranks["window"] == "a"], "window", "model", "rank")
    with pytest.raises(MissingColumnError):
        pw.rank_lines(ranks, "window", "model", "missing")
