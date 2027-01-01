"""The night palette against the data-visualisation checks for a dark surface, and the helpers that adapt to it."""

import math

import numpy as np
import pytest

import pweza as pw
from pweza.colour import contrast_ratio, lighten_to_contrast, simulate
from pweza.colour.convert import to_oklab

pytestmark = pytest.mark.unit

DARK_LIGHTNESS_BAND = (0.48, 0.70)  # the band the data-viz validator reports for a dark surface
CHROMA_FLOOR = 0.10
NEIGHBOUR_DISTANCE = 15.0
NIGHT = pw.NIGHT


def test_the_night_hues_sit_in_the_dark_lightness_band_above_the_chroma_floor_and_reach_contrast():
    for colour in (NIGHT.subject, NIGHT.highlight):
        lightness, green_red, blue_yellow = to_oklab(colour)
        assert DARK_LIGHTNESS_BAND[0] <= lightness <= DARK_LIGHTNESS_BAND[1], colour
        assert math.hypot(green_red, blue_yellow) >= CHROMA_FLOOR, colour
        assert contrast_ratio(colour, NIGHT.background) >= 3.0, colour


def test_the_subject_and_the_highlight_stay_far_apart_in_normal_vision_and_under_each_deficiency():
    first, second = (to_oklab(colour) * 100 for colour in (NIGHT.subject, NIGHT.highlight))
    assert math.dist(first, second) >= NEIGHBOUR_DISTANCE
    for deficiency in ("protanopia", "deuteranopia", "tritanopia"):
        simulated = [to_oklab(simulate(colour, deficiency)) * 100 for colour in (NIGHT.subject, NIGHT.highlight)]
        assert math.dist(*simulated) >= 8.0, deficiency


def test_text_roles_reach_the_text_contrast_on_the_dark_surface():
    for colour in (NIGHT.ink, NIGHT.grey_dark, NIGHT.highlight_dark):
        assert contrast_ratio(colour, NIGHT.background) >= 4.5, colour


def test_the_danger_colour_is_reserved_reaches_contrast_and_stays_apart_from_every_category():
    assert contrast_ratio(NIGHT.danger, NIGHT.background) >= 3.0
    danger = to_oklab(NIGHT.danger) * 100
    assert all(math.dist(danger, to_oklab(colour) * 100) >= NEIGHBOUR_DISTANCE for colour in NIGHT.series)
    for deficiency in ("protanopia", "deuteranopia", "tritanopia"):
        seen = to_oklab(simulate(NIGHT.danger, deficiency)) * 100
        assert all(math.dist(seen, to_oklab(simulate(colour, deficiency)) * 100) >= 8.0 for colour in NIGHT.series)


def test_a_dark_palette_knows_it_is_dark_and_the_light_ones_do_not():
    assert NIGHT.dark and not pw.OCEAN.dark and not pw.PWEZA.dark


def test_readable_lightens_on_a_dark_surface_and_darkens_on_a_light_one():
    dark_label = NIGHT.readable("#1D5E82")
    assert contrast_ratio(dark_label, NIGHT.background) >= 4.5
    assert to_oklab(dark_label)[0] > to_oklab("#1D5E82")[0]
    assert to_oklab(pw.OCEAN.readable(pw.OCEAN.highlight))[0] < to_oklab(pw.OCEAN.highlight)[0]


def test_wash_fades_towards_the_background_and_equals_a_tint_on_white():
    assert NIGHT.wash(NIGHT.subject, 1.0).upper() == NIGHT.background.upper()
    assert NIGHT.wash(NIGHT.subject, 0.0).upper() == NIGHT.subject.upper()
    assert pw.OCEAN.wash("#000000", 0.5) == "#808080"
    assert pw.OCEAN.wash(pw.OCEAN.subject, 0.9) == pw.OCEAN.role_tint("subject", 0.9)
    with pytest.raises(ValueError, match="between zero and one"):
        NIGHT.wash(NIGHT.subject, 1.5)


def test_a_pale_end_of_a_scale_is_dark_on_a_dark_surface():
    pale, subject = NIGHT.scale("sequential")
    assert to_oklab(pale)[0] < to_oklab(subject)[0]
    assert contrast_ratio(pale, NIGHT.background) < contrast_ratio(subject, NIGHT.background)


def test_lightening_reaches_the_ratio_and_leaves_a_colour_that_already_passes():
    assert contrast_ratio(lighten_to_contrast("#1D5E82", "#0F172A", 4.5), "#0F172A") >= 4.5
    assert lighten_to_contrast("#E2E8F0", "#0F172A", 4.5) == "#E2E8F0"
    with pytest.raises(ValueError, match="no lighter shade"):
        lighten_to_contrast("#808080", "#F0F0F0", 4.5)


def test_the_night_preset_is_named_and_uses_the_night_palette():
    assert pw.preset("night").palette is NIGHT


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_a_chart_draws_on_the_dark_surface_on_every_engine(backend, tmp_path):
    import pandas as pd

    frame = pd.DataFrame({"hour": np.arange(24), "load": np.sin(np.arange(24) / 4), "lower": -1.0, "upper": 1.0})
    figure = pw.line(frame, "hour", "load", lower="lower", upper="upper", style="night", backend=backend)
    path = pw.save(figure, tmp_path / "night.png")
    from PIL import Image

    image = Image.open(path).convert("RGB")
    corner = np.asarray(image)[2, 2]
    assert int(corner.sum()) < 150, corner  # the figure background is dark, not white
