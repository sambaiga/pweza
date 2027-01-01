"""Tests of the layout of the direct and recursive strategies."""

import pytest

from pweza.diagrams import strategies_layout
from pweza.diagrams.strategies import input_text

pytestmark = pytest.mark.unit


def test_the_direct_strategy_has_one_model_for_each_horizon_and_one_history():
    layout = strategies_layout("direct", horizons=3, width=5.0)
    texts = [block.text for block in layout.blocks]
    assert texts.count("History") == 1
    assert {"Model 1", "Model 2", "Model 3"} <= set(texts) and len(layout.links) == 6


def test_the_history_of_the_direct_strategy_spans_every_row():
    layout = strategies_layout("direct", horizons=3, width=5.0)
    history = next(block for block in layout.blocks if block.text == "History")
    tops = [block.box[1] + block.box[3] for block in layout.blocks if block.text.startswith("Forecast")]
    assert history.box[1] + history.box[3] == pytest.approx(max(tops))


def test_the_recursive_strategy_reuses_one_model_and_feeds_each_forecast_back():
    layout = strategies_layout("recursive", horizons=3, width=5.0)
    texts = [block.text for block in layout.blocks]
    assert texts.count("Model") == 3 and "History and t+1, t+2" in texts
    feedback = [link for link in layout.links if len(link.points) == 4]
    assert len(feedback) == 2 and feedback[0].label == "fed back" and feedback[1].label is None


def test_the_recursive_strategy_is_taller_than_the_direct_one():
    assert strategies_layout("recursive", width=5.0).height > strategies_layout("direct", width=5.0).height


def test_the_inputs_grow_by_one_forecast_at_each_step():
    assert [input_text(step) for step in (1, 2, 3)] == ["History", "History and t+1", "History and t+1, t+2"]


@pytest.mark.parametrize(("kind", "horizons"), [("mixed", 3), ("direct", 1), ("direct", 6)])
def test_an_unknown_kind_or_too_few_or_many_horizons_is_refused(kind, horizons):
    with pytest.raises(ValueError, match=r"strategy|horizons"):
        strategies_layout(kind, horizons=horizons, width=5.0)


def test_a_box_too_narrow_for_its_words_is_refused():
    with pytest.raises(ValueError, match="word"):
        strategies_layout("direct", width=1.6)
