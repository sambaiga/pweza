"""Tests of the palette: the accessibility rules of the family hold for both presets."""

from dataclasses import asdict
from itertools import pairwise

import pytest

from pweza import BOOK, PWEZA
from pweza.colour import contrast_ratio, smallest_distance
from pweza.errors import UnknownChoiceError

pytestmark = pytest.mark.unit
PRESETS = [BOOK, PWEZA]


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
        BOOK.categories(count)


def test_categories_are_a_prefix_of_the_series():
    assert BOOK.categories(2) == BOOK.series[:2]


def test_a_palette_rejects_a_role_that_is_not_a_hex_colour():
    with pytest.raises(ValueError, match="expected a colour"):
        BOOK.__class__(**{**asdict(BOOK), "ink": "navy"})


def test_ramps_start_from_the_roles():
    assert BOOK.sequential(5)[-1] == BOOK.subject
    middle = BOOK.diverging(5)
    assert (middle[0], middle[2], middle[-1]) == (BOOK.subject, BOOK.background, BOOK.highlight)


def test_tint_of_a_role_is_lighter_and_an_unknown_role_is_refused():
    assert BOOK.role_tint("subject", 1.0) == "#FFFFFF"
    with pytest.raises(ValueError, match="unknown role 'colour'"):
        BOOK.role_tint("colour")


def test_the_book_categories_are_the_books_four_in_the_books_order():
    assert BOOK.series == (BOOK.subject, BOOK.highlight, BOOK.ink, BOOK.support)
    assert BOOK.series == ("#0369A1", "#E26029", "#1E293B", "#81B4D0")


@pytest.mark.parametrize("palette", [BOOK, PWEZA], ids=["book", "pweza"])
def test_the_four_categories_keep_a_greyscale_and_colour_vision_distance(palette):
    from pweza.colour import lightness, smallest_distance

    steps = sorted(lightness(colour) for colour in palette.series)
    assert min(second - first for first, second in pairwise(steps)) >= 12
    assert smallest_distance(list(palette.series)) >= 10


def test_the_clusters_are_six_and_start_with_the_categories():
    assert len(BOOK.clusters) == 6 and BOOK.clusters[:4] == BOOK.series
    assert BOOK.clusters[4] == BOOK.highlight_dark and BOOK.clusters[5] == BOOK.deep_subject


def test_colouring_refuses_more_than_six_unordered_groups_and_offers_the_alternatives():
    names = list("abcdefg")
    with pytest.raises(ValueError, match="cannot identify 7 unordered groups"):
        BOOK.colouring(names)
    assert BOOK.colouring(names, focus="d")["d"] == BOOK.subject
    assert set(BOOK.colouring(names, focus="d").values()) == {BOOK.subject, BOOK.grey}
    ramp = BOOK.colouring(names, ordered=True)
    assert len(set(ramp.values())) == 7


def test_colouring_names_the_unknown_focus():
    with pytest.raises(ValueError, match="focus 'z'"):
        BOOK.colouring(["a", "b"], focus="z")


def test_readable_keeps_blue_and_slate_and_darkens_orange_and_light_blue():
    from pweza.colour import contrast_ratio

    assert BOOK.readable(BOOK.subject) == BOOK.subject and BOOK.readable(BOOK.ink) == BOOK.ink
    for colour in (BOOK.highlight, BOOK.support, BOOK.grey_dark):
        assert contrast_ratio(BOOK.readable(colour), BOOK.background) >= 4.5
    assert BOOK.readable(BOOK.highlight) != BOOK.highlight


@pytest.mark.parametrize("name", ["sequential", "diverging", "worst_best", "coverage"])
def test_every_named_scale_is_a_list_of_hex_anchors_that_starts_from_the_roles(name):
    anchors = BOOK.scale(name)
    assert len(anchors) >= 2 and all(anchor.startswith("#") and len(anchor) == 7 for anchor in anchors)


def test_the_sequential_scale_runs_from_a_pale_subject_to_the_subject():
    anchors = BOOK.scale("sequential")
    assert anchors[-1] == BOOK.subject and contrast_ratio(anchors[0], BOOK.background) < 1.3


def test_the_diverging_scale_passes_through_the_background_between_subject_and_highlight():
    assert BOOK.scale("diverging") == [BOOK.subject, BOOK.background, BOOK.highlight]


def test_the_coverage_scale_marks_under_coverage_with_the_danger_colour_and_the_nominal_level_white():
    assert BOOK.scale("coverage") == [BOOK.danger, BOOK.background, BOOK.subject]


def test_the_worst_best_scale_ends_in_the_subject_and_starts_in_a_pale_highlight():
    anchors = BOOK.scale("worst_best")
    assert anchors[-1] == BOOK.subject and anchors[1] == BOOK.background
    assert contrast_ratio(anchors[0], BOOK.background) < 2.0


def test_an_unknown_scale_lists_the_valid_ones():
    with pytest.raises(UnknownChoiceError, match="choose one of sequential, diverging, worst_best, coverage"):
        BOOK.scale("rainbow")


def test_a_significant_cell_is_pale_and_one_that_is_not_is_dark():
    significant, not_significant = BOOK.significance
    assert contrast_ratio(significant, BOOK.background) < 1.3
    assert contrast_ratio(not_significant, BOOK.background) > 3.0
