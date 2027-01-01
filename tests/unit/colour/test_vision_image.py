"""Tests of the simulation of colour vision on a whole picture."""

import numpy as np
import pytest

from pweza.colour import simulate
from pweza.colour.vision import simulate_image
from pweza.errors import UnknownChoiceError

pytestmark = pytest.mark.unit


def picture(*colours: tuple[int, int, int]) -> np.ndarray:
    return np.array([colours], dtype=np.uint8)


def test_greyscale_gives_equal_channels_and_keeps_white_and_black():
    result = simulate_image(picture((255, 255, 255), (0, 0, 0), (0, 105, 160)), "greyscale")
    assert result[0, 0].tolist() == [255, 255, 255] and result[0, 1].tolist() == [0, 0, 0]
    assert len(set(result[0, 2].tolist())) == 1


def test_greyscale_orders_colours_by_luminance():
    dark, light = simulate_image(picture((0, 105, 160), (129, 180, 208)), "greyscale")[0, :, 0]
    assert dark < light


@pytest.mark.parametrize("deficiency", ["protanopia", "deuteranopia", "tritanopia"])
def test_a_picture_agrees_with_the_colour_by_colour_simulation(deficiency):
    colour = (226, 96, 41)
    hexed = "#{:02X}{:02X}{:02X}".format(*colour)
    expected = simulate(hexed, deficiency).lstrip("#")
    seen = simulate_image(picture(colour), deficiency)[0, 0]
    assert "".join(f"{value:02X}" for value in seen) == expected


def test_the_alpha_channel_is_kept():
    result = simulate_image(np.array([[[10, 20, 30, 77]]], dtype=np.uint8), "protanopia")
    assert result[0, 0, 3] == 77


def test_an_unknown_vision_and_a_wrong_shape_are_refused():
    with pytest.raises(UnknownChoiceError, match="greyscale"):
        simulate_image(picture((1, 2, 3)), "blind")
    with pytest.raises(ValueError, match="channels"):
        simulate_image(np.zeros((2, 2), dtype=np.uint8), "greyscale")
