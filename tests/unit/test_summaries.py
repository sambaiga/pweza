import numpy as np
import pandas as pd
import pytest

from pweza import summaries
from pweza.summaries import MEAN_NAME, correlations, extremes, rescale, with_mean


def daily_scores() -> pd.DataFrame:
    generator = np.random.default_rng(7)
    return pd.DataFrame(
        {
            "condition": np.repeat(["quantile", "fpqr", "uniform"], 30),
            "day": np.tile(np.arange(30), 3),
            "score": generator.gamma(2.0, 2.0, 90),
        }
    )


def old_best_worst(scores: pd.DataFrame, value: str) -> pd.DataFrame:
    """The computation both diagnostics modules of the experiment repositories used before the move."""
    table = scores.groupby("condition")[value].agg(best="min", worst="max")
    return table.loc[(table["worst"] - table["best"]).sort_values().index]


def old_normalised(summary: pd.DataFrame, metric: str, lower: bool) -> dict[tuple[str, str], float]:
    """The per-cell loop of ``normalised_comparison`` in both repositories."""
    found = {}
    for dataset in dict.fromkeys(summary["dataset"]):
        part = summary[summary["dataset"] == dataset].set_index("condition")[metric]
        low, high = part.min(), part.max()
        for condition in part.index:
            value = part.get(condition, np.nan)
            if high == low or not np.isfinite(value):
                found[(dataset, condition)] = np.nan
            else:
                found[(dataset, condition)] = (high - value) / (high - low) if lower else (value - low) / (high - low)
    return found


def test_extremes_reproduce_the_best_and_worst_day_of_both_repositories_and_order_by_gap():
    scores = daily_scores()
    expected = old_best_worst(scores, "score")
    found = extremes(scores, "condition", "score")
    assert list(found["condition"]) == list(expected.index)
    np.testing.assert_allclose(found[["best", "worst"]].to_numpy(), expected.to_numpy(), atol=1e-12)
    assert (found["worst"] - found["best"]).is_monotonic_increasing


def test_extremes_ignore_missing_values_and_name_a_missing_column():
    scores = pd.DataFrame({"g": list("aab"), "v": [np.nan, 2.0, 1.0]})
    assert extremes(scores, "g", "v").set_index("g").loc["a", "best"] == 2.0
    with pytest.raises(KeyError):
        extremes(scores, "g", "missing")


@pytest.mark.parametrize("lower", [True, False])
def test_rescale_reproduces_the_normalised_comparison_of_both_repositories(lower):
    generator = np.random.default_rng(3)
    summary = pd.DataFrame(
        {
            "dataset": np.repeat(["ds1", "ds2", "ds3"], 4),
            "condition": np.tile(["a", "b", "c", "d"], 3),
            "metric": generator.normal(5.0, 2.0, 12),
        }
    )
    summary.loc[8:11, "metric"] = 2.0  # a dataset on which every condition ties
    summary.loc[1, "metric"] = np.nan
    expected = old_normalised(summary, "metric", lower)
    found = rescale(summary, "dataset", "metric", lower_is_better=lower)
    for row, value in found.items():
        reference = expected[(summary.loc[row, "dataset"], summary.loc[row, "condition"])]
        assert (np.isnan(value) and np.isnan(reference)) or value == pytest.approx(reference, abs=1e-12)
    assert found.between(0, 1).sum() == found.notna().sum()


def test_rescale_gives_one_to_the_best_and_zero_to_the_worst_of_each_group():
    frame = pd.DataFrame({"set": list("aaabbb"), "error": [1.0, 2.0, 3.0, 10.0, 30.0, 20.0]})
    assert rescale(frame, "set", "error").tolist() == [1.0, 0.5, 0.0, 1.0, 0.0, 0.5]
    assert rescale(frame, "set", "error", lower_is_better=False).tolist() == [0.0, 0.5, 1.0, 0.0, 1.0, 0.5]


def test_with_mean_appends_the_mean_column_last_and_orders_rows_by_distance_from_the_target():
    frame = pd.DataFrame(
        {
            "m": np.repeat(["far", "near"], 3),
            "fold": np.tile([1, 2, 3], 2),
            "cov": [0.5, 0.6, 0.7, 0.88, 0.9, 0.92],
        }
    )
    long = with_mean(frame, "m", "fold", "cov", target=0.9)
    assert list(dict.fromkeys(long["m"])) == ["near", "far"]
    assert list(dict.fromkeys(long["fold"])) == ["1", "2", "3", MEAN_NAME]
    means = long[long["fold"] == MEAN_NAME].set_index("m")["cov"]
    assert means["near"] == pytest.approx(0.9) and means["far"] == pytest.approx(0.6)


def test_with_mean_averages_repeats_and_keeps_first_seen_order_without_a_target():
    frame = pd.DataFrame({"m": ["b", "b", "a"], "fold": [1, 1, 1], "v": [1.0, 3.0, 5.0]})
    long = with_mean(frame, "m", "fold", "v")
    assert list(dict.fromkeys(long["m"])) == ["b", "a"]
    assert long[(long["m"] == "b") & (long["fold"] == "1")]["v"].item() == 2.0


def test_correlations_match_the_correlation_matrix_of_the_columns():
    generator = np.random.default_rng(2)
    first = generator.normal(size=200)
    frame = pd.DataFrame(
        {"a": first, "b": 0.8 * first + generator.normal(0, 0.6, 200), "c": generator.normal(size=200)}
    )
    long = correlations(frame, ["a", "b", "c"])
    assert list(long.columns) == ["row", "column", "correlation"]
    assert len(long) == 9
    matrix = long["correlation"].to_numpy().reshape(3, 3)
    assert long["row"].tolist() == ["a"] * 3 + ["b"] * 3 + ["c"] * 3
    assert long["column"].tolist() == ["a", "b", "c"] * 3
    np.testing.assert_allclose(matrix, np.corrcoef(frame.to_numpy().T), atol=1e-12)
    assert (np.diag(matrix) == 1.0).all()


def test_a_rank_correlation_ignores_a_monotone_transform():
    frame = pd.DataFrame({"a": np.arange(1.0, 30.0)})
    frame = frame.assign(b=np.exp(frame["a"]))
    assert correlations(frame, ["a", "b"], method="spearman")["correlation"].min() == pytest.approx(1.0)
    assert correlations(frame, ["a", "b"])["correlation"].min() < 0.9


def test_correlations_refuse_one_column_and_an_unknown_method():
    frame = pd.DataFrame({"a": [1.0, 2.0, 4.0], "b": [3.0, 1.0, 2.0]})
    with pytest.raises(ValueError, match="at least two"):
        correlations(frame, ["a"])
    with pytest.raises(ValueError, match="method"):
        correlations(frame, ["a", "b"], method="cosine")
    with pytest.raises(KeyError):
        correlations(frame, ["a", "z"])


def test_cumulative_gives_the_share_at_or_below_each_sorted_value():
    from pweza.summaries import cumulative

    sample = pd.DataFrame({"error": [3.0, 1.0, np.nan, 2.0, 4.0]})
    result = cumulative(sample, "error")
    assert result["error"].tolist() == [1.0, 2.0, 3.0, 4.0]
    assert result["probability"].tolist() == [0.25, 0.5, 0.75, 1.0]


def test_cumulative_survival_is_the_complement_and_ends_at_zero():
    from pweza.summaries import cumulative

    sample = pd.DataFrame({"error": [3.0, 1.0, 2.0, 4.0]})
    survival = cumulative(sample, "error", survival=True)["probability"].to_numpy()
    assert survival.tolist() == [0.75, 0.5, 0.25, 0.0]


def test_cumulative_summarises_each_sample_on_its_own_in_order_of_first_appearance():
    from pweza.summaries import cumulative

    frame = pd.DataFrame({"model": ["b", "b", "a", "a", "a"], "error": [2.0, 1.0, 9.0, 7.0, 8.0]})
    result = cumulative(frame, "error", by="model")
    assert result["model"].tolist() == ["b", "b", "a", "a", "a"]
    assert result["error"].tolist() == [1.0, 2.0, 7.0, 8.0, 9.0]
    assert result["probability"].round(3).tolist() == [0.5, 1.0, 0.333, 0.667, 1.0]


def test_quantile_pairs_of_a_normal_sample_lie_on_the_diagonal():
    from pweza.summaries import quantile_pairs

    sample = pd.DataFrame({"error": np.random.default_rng(0).normal(5.0, 2.0, 2000)})
    pairs = quantile_pairs(sample, "error")
    centre = pairs[pairs["theoretical"].abs() < 1.96]  # the extreme order statistics of a sample wander
    assert (centre["sample"] - centre["theoretical"]).abs().max() < 0.15
    assert pairs["sample"].mean() == pytest.approx(0.0, abs=1e-9)
    assert pairs["sample"].std() == pytest.approx(1.0)


def test_quantile_pairs_of_a_heavy_tail_leave_the_diagonal_at_the_ends():
    from pweza.summaries import quantile_pairs

    sample = pd.DataFrame({"error": np.random.default_rng(1).standard_t(3, 2000)})
    pairs = quantile_pairs(sample, "error")
    ends = pairs.iloc[[0, -1]]
    assert (ends["sample"].abs() > ends["theoretical"].abs()).all()


def test_quantile_pairs_standardise_each_group_and_keep_their_order():
    from pweza.summaries import quantile_pairs

    frame = pd.DataFrame({"model": ["b"] * 5 + ["a"] * 5, "error": [1.0, 2, 3, 4, 9, 10, 20, 30, 40, 50]})
    pairs = quantile_pairs(frame, "error", by="model")
    assert list(pairs["model"].unique()) == ["b", "a"]
    assert pairs.groupby("model")["sample"].mean().abs().max() < 1e-9
    assert pairs.groupby("model").size().tolist() == [5, 5]


def test_quantile_pairs_refuse_a_sample_without_spread_or_with_two_values():
    from pweza.summaries import quantile_pairs

    with pytest.raises(ValueError, match="at least three"):
        quantile_pairs(pd.DataFrame({"error": [1.0, 2.0]}), "error")
    with pytest.raises(ValueError, match="some spread"):
        quantile_pairs(pd.DataFrame({"error": [2.0, 2.0, 2.0]}), "error")


def test_quantile_pairs_at_levels_give_one_row_per_level_on_the_same_curve():
    from pweza.summaries import quantile_pairs

    sample = pd.DataFrame({"error": np.random.default_rng(2).normal(0.0, 1.0, 5000)})
    pairs = quantile_pairs(sample, "error", levels=40)
    assert len(pairs) == 40
    assert pairs["theoretical"].is_monotonic_increasing
    assert (pairs["sample"] - pairs["theoretical"]).abs().max() < 0.15


def test_a_mean_interval_holds_the_mean_and_is_reproducible_with_its_seed():
    generator = np.random.default_rng(5)
    data = pd.DataFrame({"day": ["Mon"] * 60 + ["Tue"] * 60, "peak": generator.gamma(3.0, 1.0, 120)})
    first = summaries.mean_interval(data, "day", "peak", seed=3)
    again = summaries.mean_interval(data, "day", "peak", seed=3)
    assert first.equals(again)
    assert first["day"].tolist() == ["Mon", "Tue"] and first["count"].tolist() == [60, 60]
    assert ((first["low"] < first["mean"]) & (first["mean"] < first["high"])).all()
    assert first["mean"].tolist() == pytest.approx(data.groupby("day", sort=False)["peak"].mean().tolist())


def test_a_higher_level_widens_the_interval():
    data = pd.DataFrame({"day": "Mon", "peak": np.random.default_rng(1).normal(5, 2, 80)}, index=range(80))
    narrow = summaries.mean_interval(data, "day", "peak", level=0.5)
    wide = summaries.mean_interval(data, "day", "peak", level=0.99)
    assert (wide["high"] - wide["low"]).iloc[0] > (narrow["high"] - narrow["low"]).iloc[0]


def test_a_mean_interval_by_two_columns_keeps_both_and_the_order_of_appearance():
    data = pd.DataFrame(
        {"day": ["Tue", "Mon", "Tue", "Mon"] * 5, "season": ["Wet", "Dry", "Dry", "Wet"] * 5, "peak": range(20)}
    )
    result = summaries.mean_interval(data, ["day", "season"], "peak")
    assert list(result.columns) == ["day", "season", "mean", "low", "high", "count"]
    assert list(zip(result["day"], result["season"], strict=True)) == [
        ("Tue", "Wet"),
        ("Mon", "Dry"),
        ("Tue", "Dry"),
        ("Mon", "Wet"),
    ]


def test_a_mean_interval_refuses_a_bad_level_a_few_resamples_and_an_empty_group():
    data = pd.DataFrame({"day": ["Mon", "Tue"], "peak": [1.0, float("nan")]})
    with pytest.raises(ValueError, match="level"):
        summaries.mean_interval(data, "day", "peak", level=1.0)
    with pytest.raises(ValueError, match="resamples"):
        summaries.mean_interval(data, "day", "peak", resamples=10)
    with pytest.raises(ValueError, match="no values"):
        summaries.mean_interval(data, "day", "peak")


def test_letter_values_nest_the_quartiles_inside_wider_tails_and_follow_the_sample_size():
    data = pd.DataFrame({"day": ["Mon"] * 128 + ["Tue"] * 16, "peak": list(range(128)) + list(range(16))})
    result = summaries.letter_values(data, "day", "peak")
    mon = result[result["day"] == "Mon"]
    assert mon["level"].tolist() == [1, 2, 3, 4] and result[result["day"] == "Tue"]["level"].tolist() == [1]
    assert (mon["low"].diff().dropna() < 0).all() and (mon["high"].diff().dropna() > 0).all()
    assert mon["low"].iloc[0] == pytest.approx(np.quantile(range(128), 0.25))
    assert mon["median"].eq(63.5).all() and mon["count"].eq(128).all()


def test_letter_values_can_be_given_a_number_of_levels_and_refuse_a_bad_one():
    data = pd.DataFrame({"day": "Mon", "peak": range(64)})
    assert len(summaries.letter_values(data, "day", "peak", levels=2)) == 2
    with pytest.raises(ValueError, match="at least 1"):
        summaries.letter_values(data, "day", "peak", levels=0)
    with pytest.raises(ValueError, match="no values"):
        summaries.letter_values(pd.DataFrame({"day": ["Mon"], "peak": [float("nan")]}), "day", "peak")
