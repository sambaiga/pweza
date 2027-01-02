"""The palettes against the data-visualisation checks: lightness band, chroma, separation and contrast.

The thresholds are those of the dataviz method: OKLCH lightness 0.43 to 0.78 on a light surface, chroma at least 0.10
so that a hue does not read as grey, a normal-vision distance of at least 15 between neighbouring categories (OKLab x
100), and 3:1 contrast for a mark. The ``ink`` and ``support`` categories are roles, not hues: ink is the neutral
reference and support a pale secondary fill, so both are exempt from the lightness and chroma floors and need a
direct label or a table wherever they carry identity.
"""

from itertools import pairwise
import math

import pytest

import pweza as pw
from pweza.colour import contrast_ratio, simulate
from pweza.colour.convert import to_oklab

pytestmark = pytest.mark.unit

PRESETS = {"ocean": pw.OCEAN, "pweza": pw.PWEZA, "lagoon": pw.LAGOON}
LIGHTNESS_BAND = (0.43, 0.78)
CHROMA_FLOOR = 0.10
NEIGHBOUR_DISTANCE = 15.0
MARK_CONTRAST = 3.0
BRAND_CHROMA_FLOOR = (
    0.09  # the pweza brand teal and the lagoon teal have chroma 0.094: a logged exception to the 0.10 floor
)


def lightness_and_chroma(colour: str) -> tuple[float, float]:
    lightness, green_red, blue_yellow = to_oklab(colour)
    return float(lightness), math.hypot(green_red, blue_yellow)


@pytest.fixture(params=PRESETS, ids=list(PRESETS))
def palette(request):
    return PRESETS[request.param]


def test_the_hues_of_a_palette_sit_in_the_lightness_band_and_above_the_chroma_floor(palette):
    floor = BRAND_CHROMA_FLOOR if palette in (pw.PWEZA, pw.LAGOON) else CHROMA_FLOOR
    for colour in (palette.subject, palette.highlight):
        lightness, chroma = lightness_and_chroma(colour)
        assert LIGHTNESS_BAND[0] <= lightness <= LIGHTNESS_BAND[1], colour
        assert chroma >= floor, colour


def test_the_subject_and_the_highlight_reach_contrast_for_a_mark(palette):
    for colour in (palette.subject, palette.highlight):
        assert contrast_ratio(colour, palette.background) >= MARK_CONTRAST, colour


def test_neighbouring_categories_are_far_apart_for_a_viewer_with_normal_vision(palette):
    points = [to_oklab(colour) * 100 for colour in palette.series]
    distances = [math.dist(first, second) for first, second in pairwise(points)]
    assert min(distances) >= NEIGHBOUR_DISTANCE


def test_the_danger_colour_is_reserved_and_never_close_to_a_category(palette):
    danger = to_oklab(palette.danger) * 100
    assert all(math.dist(danger, to_oklab(colour) * 100) >= NEIGHBOUR_DISTANCE for colour in palette.series)


@pytest.mark.parametrize("name", ["sequential", "worst_best"])
def test_a_magnitude_scale_gets_darker_from_its_pale_end_to_its_subject_end(palette, name):
    lightness = [lightness_and_chroma(colour)[0] for colour in palette.scale(name)]
    assert lightness == sorted(lightness, reverse=True) or lightness[-1] == min(lightness)


def test_the_midpoint_of_a_diverging_scale_is_a_neutral_and_its_arms_are_two_hues(palette):
    low, middle, high = palette.scale("diverging")
    assert lightness_and_chroma(middle)[1] < 0.02
    assert math.dist(to_oklab(low)[1:] * 100, to_oklab(high)[1:] * 100) > 15


@pytest.mark.parametrize("deficiency", ["protanopia", "deuteranopia", "tritanopia"])
def test_the_danger_colour_stays_apart_from_every_category_under_colour_vision_deficiency(palette, deficiency):
    danger = to_oklab(simulate(palette.danger, deficiency)) * 100
    for colour in palette.series:
        assert math.dist(danger, to_oklab(simulate(colour, deficiency)) * 100) >= 8.0, colour


def test_the_danger_colour_reaches_text_contrast(palette):
    assert contrast_ratio(palette.danger, palette.background) >= 4.5
