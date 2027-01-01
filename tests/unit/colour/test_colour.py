"""Tests of the colour layer: round trips, known contrast values and the documented errors."""

from hypothesis import given, strategies as st
import pytest

from pweza.colour import (
    blend,
    check_hex,
    colour_distance,
    contrast_ratio,
    darken_to_contrast,
    diverging,
    from_oklab,
    lightness,
    luminance,
    ramp,
    sequential,
    shade,
    simulate,
    smallest_distance,
    tint,
    to_oklab,
)
from pweza.errors import UnknownChoiceError

pytestmark = pytest.mark.unit

hex_colours = st.integers(0, 0xFFFFFF).map(lambda value: f"#{value:06X}")


@given(hex_colours)
def test_oklab_round_trip_returns_the_same_colour(colour):
    assert from_oklab(to_oklab(colour)) == colour


def test_black_on_white_has_the_maximum_contrast():
    assert contrast_ratio("#000000", "#FFFFFF") == pytest.approx(21.0)


@given(hex_colours, hex_colours)
def test_contrast_is_symmetric_and_at_least_one(first, second):
    assert contrast_ratio(first, second) == pytest.approx(contrast_ratio(second, first))
    assert contrast_ratio(first, second) >= 1.0


def test_luminance_and_lightness_of_white():
    assert luminance("#FFFFFF") == pytest.approx(1.0)
    assert lightness("#FFFFFF") == pytest.approx(100.0, abs=0.1)
    assert lightness("#000000") == 0.0


def test_at_least_leaves_a_passing_colour_unchanged():
    assert darken_to_contrast("#1E293B", "#FFFFFF", 4.5) == "#1E293B"


def test_at_least_darkens_a_failing_colour_to_the_target():
    result = darken_to_contrast("#81B4D0", "#FFFFFF", 4.5)
    assert contrast_ratio(result, "#FFFFFF") >= 4.5


def test_at_least_rejects_an_unreachable_target():
    with pytest.raises(ValueError, match="no darker shade"):
        darken_to_contrast("#000000", "#111111", 21.0)


@pytest.mark.parametrize("bad", ["0369A1", "#0369A", "red", "#GGGGGG"])
def test_check_hex_rejects_malformed_colours(bad):
    with pytest.raises(ValueError, match="expected a colour"):
        check_hex(bad)


def test_tint_and_shade_reach_white_and_black():
    assert tint("#0369A1", 1.0) == "#FFFFFF"
    assert shade("#0369A1", 1.0) == "#000000"
    assert tint("#0369A1", 0.0) == "#0369A1"


@pytest.mark.parametrize("function", [tint, shade])
def test_tint_and_shade_reject_an_amount_outside_the_unit_interval(function):
    with pytest.raises(ValueError, match="between zero and one"):
        function("#0369A1", 1.5)


def test_blend_of_one_colour_is_that_colour():
    assert blend(["#0369A1"]) == "#0369A1"


def test_blend_weights_move_the_result_towards_the_heavier_colour():
    heavy_dark = blend(["#000000", "#FFFFFF"], [3, 1])
    heavy_light = blend(["#000000", "#FFFFFF"], [1, 3])
    assert lightness(heavy_dark) < lightness(heavy_light)


@pytest.mark.parametrize(
    ("colours", "weights"), [([], None), (["#000000"], [1, 2]), (["#000000"], [0]), (["#000000"], [-1])]
)
def test_blend_rejects_invalid_input(colours, weights):
    with pytest.raises(ValueError, match=r"at least one colour|weights must"):
        blend(colours, weights)


def test_ramp_keeps_the_end_points_and_the_requested_length():
    colours = ramp("#000000", "#FFFFFF", 5)
    assert (colours[0], colours[-1], len(colours)) == ("#000000", "#FFFFFF", 5)


def test_ramp_needs_two_steps():
    with pytest.raises(ValueError, match="at least 2"):
        ramp("#000000", "#FFFFFF", 1)


def test_sequential_gets_darker_at_every_step():
    greys = [lightness(colour) for colour in sequential("#0369A1", 7)]
    assert greys == sorted(greys, reverse=True)


def test_diverging_has_the_middle_colour_in_the_centre():
    colours = diverging("#0369A1", "#E26029", 7)
    assert (colours[0], colours[3], colours[-1]) == ("#0369A1", "#FFFFFF", "#E26029")


@pytest.mark.parametrize("steps", [2, 4])
def test_diverging_needs_an_odd_number_of_steps(steps):
    with pytest.raises(ValueError, match="odd"):
        diverging("#0369A1", "#E26029", steps)


def test_a_grey_is_unchanged_by_every_deficiency():
    assert all(simulate("#808080", kind) == "#808080" for kind in ("protanopia", "deuteranopia", "tritanopia"))


def test_simulate_rejects_an_unknown_deficiency():
    with pytest.raises(UnknownChoiceError, match="choose one of"):
        simulate("#FF0000", "blindness")


def test_red_and_green_are_close_for_a_deuteranope_but_far_for_normal_vision():
    assert colour_distance("#D62728", "#2CA02C", "deuteranopia") < colour_distance("#D62728", "#2CA02C")


def test_smallest_distance_of_identical_colours_is_zero_and_needs_two_colours():
    assert smallest_distance(["#0369A1", "#0369A1"]) == 0.0
    with pytest.raises(ValueError, match="at least two"):
        smallest_distance(["#0369A1"])


def test_sampling_a_scale_returns_its_anchors_at_the_ends_and_the_middle_anchor_at_half():
    from pweza.colour import sample

    anchors = ["#0369A1", "#FFFFFF", "#E26029"]
    assert (sample(anchors, 0.0), sample(anchors, 0.5), sample(anchors, 1.0)) == tuple(anchors)


def test_sampling_outside_a_scale_is_clipped_to_its_ends():
    from pweza.colour import sample

    assert sample(["#000000", "#FFFFFF"], -3.0) == "#000000" and sample(["#000000", "#FFFFFF"], 7.0) == "#FFFFFF"


def test_a_sample_between_two_anchors_is_between_them_in_lightness():
    from pweza.colour import lightness, sample

    assert lightness("#000000") < lightness(sample(["#000000", "#FFFFFF"], 0.5)) < lightness("#FFFFFF")


def test_a_scale_needs_two_colours():
    from pweza.colour import sample

    with pytest.raises(ValueError, match="at least two"):
        sample(["#000000"], 0.5)
