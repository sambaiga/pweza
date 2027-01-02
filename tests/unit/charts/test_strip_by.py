"""Tests of the second category of the strip chart: groups dodged side by side within each category."""

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.errors import UnsupportedFeatureError


def dodged_frame() -> pd.DataFrame:
    generator = np.random.default_rng(3)
    rows = [
        (day, season, float(peak))
        for day in ("Mon", "Tue")
        for season, centre in (("Dry", 6.0), ("Wet", 7.0))
        for peak in generator.normal(centre, 0.5, 20)
    ]
    return pd.DataFrame(rows, columns=["day", "season", "peak"])


def test_groups_are_dodged_side_by_side_within_each_category_and_keep_their_own_means():
    from pweza.charts.strip import StripSpec, jittered_positions, summaries

    frame = dodged_frame()
    spec = StripSpec(
        "day", "peak", ["Mon", "Tue"], 0, by="season", names=["Dry", "Wet"], colours=["#000000", "#111111"]
    )
    dots = jittered_positions(frame, spec)
    means, _ = summaries(dots, spec)
    assert sorted(set(dots["centre"].round(3))) == [0.8, 1.2, 1.8, 2.2]
    assert (dots["scattered"] - dots["centre"]).abs().max() <= 0.4 * spec.slot + 1e-9
    dry = means[(means["group"] == "Dry") & (means["centre"].round(3) == 0.8)]["y"].iloc[0]
    assert dry == pytest.approx(frame[(frame["day"] == "Mon") & (frame["season"] == "Dry")]["peak"].mean())


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
@pytest.mark.parametrize("boxes", [False, True])
def test_a_strip_by_a_second_category_draws_on_every_engine(backend, boxes):
    figure = pw.strip(dodged_frame(), "day", "peak", by="season", boxes=boxes, backend=backend)
    assert figure is not None
    if backend == "matplotlib":
        assert [text.get_text() for text in figure.axes[0].get_legend().get_texts()] == ["Dry", "Wet"]


def test_a_strip_by_a_second_category_cannot_also_draw_clouds():
    with pytest.raises(UnsupportedFeatureError, match="one group at a time"):
        pw.strip(dodged_frame(), "day", "peak", by="season", clouds=True)
