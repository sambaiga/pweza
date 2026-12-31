"""Colour-vision deficiency: how a colour looks to a viewer who lacks one cone, and how far apart two colours stay."""

import numpy as np

from pweza.choices import DEFICIENCIES
from pweza.colour.convert import from_linear, hex_to_rgb, rgb_to_hex, to_linear, to_oklab
from pweza.errors import UnknownChoiceError

# Machado, Oliveira and Fernandes (2009), severity 1.0, applied to linear-light RGB.
DEFICIENCY_MATRICES = {
    "protanopia": np.array(
        [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]]
    ),
    "deuteranopia": np.array(
        [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]]
    ),
    "tritanopia": np.array(
        [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]]
    ),
}


def simulate(colour: str, deficiency: str) -> str:
    """The colour as a viewer with one deficiency of colour-vision deficiency sees it.

    Args:
        colour: A hex colour.
        deficiency: ``"protanopia"``, ``"deuteranopia"`` or ``"tritanopia"``.

    Returns:
        The simulated hex colour.

    Raises:
        UnknownChoiceError: If ``deficiency`` is not one of the three.

    Examples:
        >>> simulate("#808080", "protanopia")
        '#808080'
    """
    if deficiency not in DEFICIENCY_MATRICES:
        raise UnknownChoiceError("colour-vision deficiency", deficiency, DEFICIENCIES)
    linear = DEFICIENCY_MATRICES[deficiency] @ to_linear(hex_to_rgb(colour))
    return rgb_to_hex(from_linear(linear))


def colour_distance(first: str, second: str, deficiency: str | None = None) -> float:
    """Distance between two colours in OKLab, times 100; with ``deficiency``, as seen with that deficiency.

    The book's rule is a distance of at least 10 for every pair of categories under each of the three deficiencies.

    Args:
        first: A hex colour.
        second: A hex colour.
        deficiency: A deficiency name, or ``None`` for normal vision.

    Returns:
        The distance; 0 for identical colours.

    Examples:
        >>> colour_distance("#FF0000", "#FF0000")
        0.0
    """
    if deficiency is not None:
        first, second = simulate(first, deficiency), simulate(second, deficiency)
    return float(100 * np.linalg.norm(to_oklab(first) - to_oklab(second)))


def smallest_distance(colours: list[str]) -> float:
    """The smallest pairwise distance over normal vision and the three deficiencies.

    Args:
        colours: Two or more hex colours.

    Returns:
        The smallest distance found; compare it with 10.

    Raises:
        ValueError: If fewer than two colours are given.

    Examples:
        >>> smallest_distance(["#000000", "#FFFFFF"]) > 90
        True
    """
    if len(colours) < 2:
        raise ValueError("at least two colours are needed")
    deficiencies: list[str | None] = [None, *DEFICIENCIES]
    return min(
        colour_distance(first, second, deficiency)
        for position, first in enumerate(colours)
        for second in colours[position + 1 :]
        for deficiency in deficiencies
    )
