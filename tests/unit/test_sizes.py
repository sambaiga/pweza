"""Tests of the named sizes, the plotting-area panel and the type scale."""

import pytest

from pweza import figure_size
from pweza.errors import UnknownChoiceError
from pweza.sizes import TEXT_WIDTH, panel, type_scale
from pweza.style import OCEAN_STYLE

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


@pytest.mark.parametrize("aspect", [1.0, 1.5, 2.0, 3.0])
@pytest.mark.parametrize("size", ["column", "half", "slide", "phone", 0.4])
def test_the_plotting_area_has_the_aspect_asked_for_at_every_size(size, aspect):
    shape = panel(size, OCEAN_STYLE, aspect=aspect, legend=True, title=True)
    assert shape.aspect == pytest.approx(aspect, rel=1e-3)
    assert 0 < shape.left + shape.right < 1 and 0 < shape.bottom + shape.top < 1


def test_a_fraction_of_the_text_width_sets_the_width():
    assert panel(0.4, OCEAN_STYLE, aspect=2.0).width == pytest.approx(TEXT_WIDTH * 0.4, abs=0.01)


def test_a_legend_and_a_title_each_make_the_figure_taller_but_not_the_plot():
    plain = panel("half", OCEAN_STYLE, aspect=2.0)
    with_legend = panel("half", OCEAN_STYLE, aspect=2.0, legend=True)
    with_title = panel("half", OCEAN_STYLE, aspect=2.0, title=True)
    assert with_legend.height > plain.height and with_title.height > plain.height
    assert with_legend.aspect == pytest.approx(plain.aspect)


def test_larger_type_needs_more_room_outside_the_plot():
    small = panel("half", OCEAN_STYLE, aspect=2.0)
    large = panel("half", OCEAN_STYLE.scaled(1.5), aspect=2.0)
    assert large.left * large.width > small.left * small.width
    assert large.height > small.height


def test_a_plot_height_replaces_the_aspect():
    shape = panel("column", OCEAN_STYLE, aspect=2.0, plot_height=3.0)
    assert shape.height * (1 - shape.bottom - shape.top) == pytest.approx(3.0)


@pytest.mark.parametrize(
    ("size", "aspect", "plot_height", "message"),
    [
        (1.5, 2.0, None, "fraction"),
        (0.0, 2.0, None, "fraction"),
        ("half", 0.0, None, "must be positive"),
        ("half", 2.0, -1.0, "must be positive"),
    ],
)
def test_a_size_or_shape_that_cannot_be_drawn_is_refused(size, aspect, plot_height, message):
    with pytest.raises(ValueError, match=message):
        panel(size, OCEAN_STYLE, aspect=aspect, plot_height=plot_height)


def test_an_unknown_size_name_is_refused():
    with pytest.raises(UnknownChoiceError, match="choose one of"):
        panel("poster", OCEAN_STYLE, aspect=2.0)


def test_type_is_set_at_the_printed_size_of_a_page_and_enlarged_for_a_slide():
    assert type_scale("column") == type_scale("half") == 1.0
    assert type_scale("slide") == pytest.approx(10.0 / TEXT_WIDTH, abs=0.01)
    assert type_scale("phone") > 1.0
    with pytest.raises(UnknownChoiceError):
        type_scale("poster")


def test_the_left_margin_grows_with_the_longest_row_name_and_never_shrinks_below_the_default():
    from pweza.sizes import panel
    from pweza.style import OCEAN_STYLE

    plain = panel("phone", OCEAN_STYLE, aspect=1.5)
    long = panel("phone", OCEAN_STYLE, aspect=1.5, row_characters=18)
    short = panel("phone", OCEAN_STYLE, aspect=1.5, row_characters=2)
    assert long.left > plain.left == short.left
    assert long.width == plain.width
