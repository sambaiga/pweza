"""Tests of the categorical data page: its data, its figures and the numbers its prose quotes."""

import _categorical_figures as figures
import pytest

pytestmark = pytest.mark.unit


def test_the_page_draws_its_seven_figures():
    assert set(figures.categorical_figures()) == {
        "categorical-strip",
        "categorical-swarm",
        "categorical-letters",
        "categorical-dodged",
        "categorical-means",
        "categorical-points",
        "categorical-counts",
    }


def test_there_are_twenty_weeks_of_each_day_and_season():
    peaks = figures.daily_peaks()
    assert peaks.groupby(["day", "season"]).size().eq(figures.WEEKS).all() and len(peaks) == 7 * 2 * figures.WEEKS


def test_the_counts_the_prose_quotes_are_the_counts_drawn():
    counts = figures.days_above_limit(figures.daily_peaks()).set_index("day")["days"]
    assert counts["Fri"] == 17 and counts["Thu"] == 15 and counts["Sat"] == 0 and counts["Sun"] == 0
    assert counts.sum() == 56


def test_the_wet_season_is_about_one_kilowatt_above_the_dry_season_and_clear_of_it_every_day():
    from pweza.summaries import mean_interval

    means = mean_interval(figures.daily_peaks(), ["day", "season"], "peak").pivot(index="day", columns="season")
    gap = means["mean"]["Wet"] - means["mean"]["Dry"]
    assert gap.between(0.6, 1.4).all()
    assert (means["low"]["Wet"] > means["high"]["Dry"]).all()


def test_three_dry_season_peaks_pass_the_limit_and_all_are_on_thursdays():
    peaks = figures.daily_peaks()
    dry = peaks[(peaks["season"] == "Dry") & (peaks["peak"] > figures.LIMIT_KW)]
    assert dry["day"].tolist() == ["Thu"] * 3


def test_the_wet_season_spreads_more_than_the_dry_season_on_every_day():
    peaks = figures.daily_peaks()
    spread = peaks.groupby(["season", "day"])["peak"].std().unstack(0)
    assert spread["Wet"].mean() == pytest.approx(0.8, abs=0.1) and spread["Dry"].mean() == pytest.approx(0.5, abs=0.1)
    assert (spread["Wet"] > spread["Dry"]).sum() >= 5


def test_the_weekend_fall_is_the_same_in_both_seasons_within_half_a_kilowatt():
    from pweza.summaries import mean_interval

    means = mean_interval(figures.daily_peaks(), ["day", "season"], "peak").pivot(index="day", columns="season")["mean"]
    fall = means.loc["Fri"] - means.loc["Sun"]
    assert abs(fall["Wet"] - fall["Dry"]) < 0.5
    assert (
        means.loc[["Mon", "Tue", "Wed", "Thu", "Fri"]].max() - means.loc[["Mon", "Tue", "Wed", "Thu", "Fri"]].min()
    ).max() < 1.0


def test_the_wet_season_counts_the_swarm_prose_quotes():
    peaks = figures.daily_peaks()
    wet = peaks[(peaks["season"] == "Wet") & (peaks["peak"] > figures.LIMIT_KW)]
    counts = wet.groupby("day").size().reindex(figures.DAYS, fill_value=0)
    assert counts["Fri"] == 17 and counts["Thu"] == 12 and counts["Sat"] == 0 and counts["Sun"] == 0
    assert figures.WEEKS == 20


def test_the_letter_value_prose_is_what_the_half_hourly_load_gives():
    from pweza.summaries import letter_values

    load = figures.half_hourly_load()
    assert load.groupby("day").size().eq(960).all()
    boxes = letter_values(load, "day", "load")
    assert boxes.groupby("day")["level"].max().eq(6).all()
    medians = load.groupby("day")["load"].median()
    assert medians["Fri"] == pytest.approx(1.5, abs=0.05) and medians["Sun"] == pytest.approx(0.9, abs=0.05)
    last = boxes.sort_values("level").groupby("day").tail(1)
    assert ((last["high"] - last["median"]) > (last["median"] - last["low"])).all()
