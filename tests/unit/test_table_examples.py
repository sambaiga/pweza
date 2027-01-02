"""Tests of the simulated tables of the tables guide."""

import _table_examples
import pytest

pytestmark = pytest.mark.integration


def test_the_neural_model_has_the_lowest_value_of_every_error_score():
    scores = _table_examples.benchmark_scores().set_index("model")
    for column in ("nrmse", "mae", "crps", "winkler"):
        assert scores[column].idxmin() == "Neural quantile"


def test_the_coverage_is_closest_to_the_nominal_level_for_the_neural_model():
    scores = _table_examples.benchmark_scores().set_index("model")
    assert (scores["coverage"] - 0.90).abs().idxmin() == "Neural quantile"


def test_skill_falls_with_the_horizon_and_the_neural_model_keeps_more_of_it():
    skill = _table_examples.skill_by_horizon()
    for column in skill.columns[1:]:
        assert skill[column].is_monotonic_decreasing
    assert (skill["neural_nrmse"] > skill["boosting_nrmse"]).all()
    assert (skill["neural_crps"] > skill["boosting_crps"]).all()


def test_the_tables_show_percentages_and_the_spanners():
    tables = _table_examples.table_examples()
    assert set(tables) == {"table-benchmark.html", "table-horizon.html", "table-benchmark-night.html"}
    assert "90.0%" in tables["table-benchmark.html"]
    assert "Probabilistic" in tables["table-benchmark.html"]
    assert "55.0%" in tables["table-horizon.html"]


def test_the_dark_preset_changes_the_table():
    tables = _table_examples.table_examples()
    assert tables["table-benchmark-night.html"] != tables["table-benchmark.html"]
