"""Tests of the palette: the accessibility rules of the family hold for both presets."""

from dataclasses import asdict
from itertools import pairwise

import pytest

from pweza import LAGOON, OCEAN, PWEZA
from pweza.colour import contrast_ratio, lightness, smallest_distance
from pweza.errors import UnknownChoiceError

pytestmark = pytest.mark.unit
PRESETS = [OCEAN, PWEZA, LAGOON]


@pytest.mark.parametrize("palette", PRESETS)
def test_text_roles_are_readable_on_the_background(palette):
    assert contrast_ratio(palette.ink, palette.background) >= 4.5
    assert contrast_ratio(palette.grey_dark, palette.background) >= 4.5


@pytest.mark.parametrize("palette", PRESETS)
def test_marks_have_at_least_the_graphics_contrast_except_the_pale_support(palette):
    assert contrast_ratio(palette.subject, palette.background) >= 3.0
    assert contrast_ratio(palette.highlight, palette.background) >= 3.0


@pytest.mark.parametrize("palette", PRESETS)
def test_the_four_categories_stay_apart_for_every_kind_of_colour_vision(palette):
    assert smallest_distance(list(palette.series)) >= 10.0


@pytest.mark.parametrize("count", [0, 5])
def test_more_than_four_categories_are_refused_with_advice(count):
    with pytest.raises(ValueError, match="group the rest"):
        OCEAN.categories(count)


def test_categories_are_a_prefix_of_the_series():
    assert OCEAN.categories(2) == OCEAN.series[:2]


def test_a_palette_rejects_a_role_that_is_not_a_hex_colour():
    with pytest.raises(ValueError, match="expected a colour"):
        OCEAN.__class__(**{**asdict(OCEAN), "ink": "navy"})


def test_ramps_start_from_the_roles():
    assert OCEAN.sequential(5)[-1] == OCEAN.subject
    middle = OCEAN.diverging(5)
    assert (middle[0], middle[2], middle[-1]) == (OCEAN.subject, OCEAN.background, OCEAN.highlight)


def test_tint_of_a_role_is_lighter_and_an_unknown_role_is_refused():
    assert OCEAN.role_tint("subject", 1.0) == "#FFFFFF"
    with pytest.raises(ValueError, match="unknown role 'colour'"):
        OCEAN.role_tint("colour")


def test_the_book_categories_are_the_books_four_in_the_books_order():
    assert OCEAN.series == (OCEAN.subject, OCEAN.highlight, OCEAN.ink, OCEAN.support)
    assert OCEAN.series == ("#0369A1", "#E26029", "#1E293B", "#81B4D0")


@pytest.mark.parametrize("palette", [OCEAN, PWEZA, LAGOON], ids=["ocean", "pweza", "lagoon"])
def test_the_four_categories_keep_a_greyscale_and_colour_vision_distance(palette):
    from pweza.colour import lightness, smallest_distance

    steps = sorted(lightness(colour) for colour in palette.series)
    assert min(second - first for first, second in pairwise(steps)) >= 12
    assert smallest_distance(list(palette.series)) >= 10


def test_the_clusters_are_six_and_start_with_the_categories():
    assert len(OCEAN.clusters) == 6 and OCEAN.clusters[:4] == OCEAN.series
    assert OCEAN.clusters[4] == OCEAN.highlight_dark and OCEAN.clusters[5] == OCEAN.deep_subject


def test_colouring_refuses_more_than_six_unordered_groups_and_offers_the_alternatives():
    names = list("abcdefg")
    with pytest.raises(ValueError, match="cannot identify 7 unordered groups"):
        OCEAN.colouring(names)
    assert OCEAN.colouring(names, focus="d")["d"] == OCEAN.subject
    assert set(OCEAN.colouring(names, focus="d").values()) == {OCEAN.subject, OCEAN.grey}
    ramp = OCEAN.colouring(names, ordered=True)
    assert len(set(ramp.values())) == 7


def test_colouring_names_the_unknown_focus():
    with pytest.raises(ValueError, match="focus 'z'"):
        OCEAN.colouring(["a", "b"], focus="z")


def test_readable_keeps_blue_and_slate_and_darkens_orange_and_light_blue():
    from pweza.colour import contrast_ratio

    assert OCEAN.readable(OCEAN.subject) == OCEAN.subject and OCEAN.readable(OCEAN.ink) == OCEAN.ink
    for colour in (OCEAN.highlight, OCEAN.support, OCEAN.grey_dark):
        assert contrast_ratio(OCEAN.readable(colour), OCEAN.background) >= 4.5
    assert OCEAN.readable(OCEAN.highlight) != OCEAN.highlight


@pytest.mark.parametrize("name", ["sequential", "diverging", "worst_best", "coverage"])
def test_every_named_scale_is_a_list_of_hex_anchors_that_starts_from_the_roles(name):
    anchors = OCEAN.scale(name)
    assert len(anchors) >= 2 and all(anchor.startswith("#") and len(anchor) == 7 for anchor in anchors)


def test_the_sequential_scale_runs_from_a_pale_subject_to_the_subject():
    anchors = OCEAN.scale("sequential")
    assert anchors[-1] == OCEAN.subject and contrast_ratio(anchors[0], OCEAN.background) < 1.3


def test_the_diverging_scale_passes_through_the_background_between_subject_and_highlight():
    low, middle, high = OCEAN.scale("diverging")
    assert middle == OCEAN.background and high == OCEAN.highlight
    assert lightness(low) < lightness(OCEAN.subject)  # a deeper shade of the subject


def test_the_coverage_scale_marks_under_coverage_with_the_danger_colour_and_the_nominal_level_white():
    low, middle, high = OCEAN.scale("coverage")
    assert low == OCEAN.danger and middle == OCEAN.background
    assert lightness(high) > lightness(OCEAN.subject)  # a lighter wash of the subject


def test_the_worst_best_scale_ends_in_the_subject_and_starts_in_a_pale_highlight():
    anchors = OCEAN.scale("worst_best")
    assert anchors[-1] == OCEAN.subject and anchors[1] == OCEAN.background
    assert contrast_ratio(anchors[0], OCEAN.background) < 2.0


def test_an_unknown_scale_lists_the_valid_ones():
    with pytest.raises(UnknownChoiceError, match="choose one of sequential, diverging, worst_best, coverage"):
        OCEAN.scale("rainbow")


def test_a_significant_cell_is_pale_and_one_that_is_not_is_dark():
    significant, not_significant = OCEAN.significance
    assert contrast_ratio(significant, OCEAN.background) < 1.3
    assert contrast_ratio(not_significant, OCEAN.background) > 3.0
