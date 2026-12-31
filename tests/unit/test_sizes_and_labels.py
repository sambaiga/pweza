"""Tests of the named figure sizes and the label capitalisation."""

import pytest

from pweza import figure_size
from pweza.errors import UnknownChoiceError
from pweza.labels import capital, hyphenated

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("name", ["column", "two_thirds", "half", "third", "slide", "phone"])
def test_every_size_is_wider_than_tall_and_positive(name):
    width, height = figure_size(name)
    assert 0 < height < width


def test_a_phone_figure_fits_a_390_pixel_screen_at_100_pixels_per_inch():
    assert figure_size("phone")[0] * 100 <= 390


def test_an_unknown_size_lists_the_valid_ones():
    with pytest.raises(UnknownChoiceError, match="choose one of column, two_thirds, half, third, slide, phone"):
        figure_size("poster")


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("hour of day", "Hour of day"),
        ("k", "K"),
        ("", ""),
        ("t-SNE", "t-SNE"),
        ("fANOVA", "fANOVA"),
        ("t-test", "T-test"),
        (3, 3),
        (None, None),
    ],
)
def test_capital_changes_only_plain_lower_case_text(given, expected):
    assert capital(given) == expected


def test_hyphenated_needs_a_hyphen_and_a_capital():
    assert hyphenated("t-SNE") and not hyphenated("t-test") and not hyphenated("ab")
