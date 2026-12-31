"""Conversions between hex, sRGB, linear RGB and OKLab; pure numpy, no plotting library."""

import re

import numpy as np
from numpy.typing import NDArray

HEX_PATTERN = re.compile(r"^#[0-9A-Fa-f]{6}$")
LINEAR_RGB_TO_LMS = np.array(
    [
        [0.4122214708, 0.5363325363, 0.0514459929],
        [0.2119034982, 0.6806995451, 0.1073969566],
        [0.0883024619, 0.2817188376, 0.6299787005],
    ]
)
LMS_TO_OKLAB = np.array(
    [
        [0.2104542553, 0.7936177850, -0.0040720468],
        [1.9779984951, -2.4285922050, 0.4505937099],
        [0.0259040371, 0.7827717662, -0.8086757660],
    ]
)
OKLAB_TO_LMS_ROOTS = np.linalg.inv(LMS_TO_OKLAB)
LMS_TO_LINEAR_RGB = np.linalg.inv(LINEAR_RGB_TO_LMS)


def check_hex(colour: str) -> str:
    """Return ``colour`` upper-cased if it is ``#RRGGBB``.

    Args:
        colour: A colour such as ``"#0369a1"``.

    Returns:
        The colour as ``#RRGGBB`` in upper case.

    Raises:
        ValueError: If ``colour`` is not a six-digit hex colour with a leading ``#``.

    Examples:
        >>> check_hex("#0369a1")
        '#0369A1'
    """
    if not isinstance(colour, str) or not HEX_PATTERN.match(colour):
        raise ValueError(f"expected a colour such as '#0369A1', got {colour!r}")
    return colour.upper()


def hex_to_rgb(colour: str) -> NDArray[np.float64]:
    """Convert ``#RRGGBB`` to sRGB channels in 0..1.

    Args:
        colour: A hex colour.

    Returns:
        Three floats, red, green and blue.

    Examples:
        >>> hex_to_rgb("#FF0000").tolist()
        [1.0, 0.0, 0.0]
    """
    text = check_hex(colour)
    return np.array([int(text[start : start + 2], 16) for start in (1, 3, 5)], dtype=np.float64) / 255.0


def rgb_to_hex(rgb: NDArray[np.float64]) -> str:
    """Convert sRGB channels in 0..1 to ``#RRGGBB``, clipping values outside the range.

    Args:
        rgb: Three floats.

    Returns:
        The hex colour.

    Examples:
        >>> rgb_to_hex(np.array([1.0, 0.5, 0.0]))
        '#FF8000'
    """
    clipped = np.clip(np.asarray(rgb, dtype=np.float64), 0.0, 1.0)
    return "#" + "".join(f"{round(float(value) * 255):02X}" for value in clipped)


def to_linear(rgb: NDArray[np.float64]) -> NDArray[np.float64]:
    """Remove the sRGB transfer curve, giving linear-light channels.

    Args:
        rgb: sRGB channels in 0..1, of any shape.

    Returns:
        Linear channels of the same shape.
    """
    values = np.asarray(rgb, dtype=np.float64)
    return np.where(values <= 0.04045, values / 12.92, ((values + 0.055) / 1.055) ** 2.4)


def from_linear(linear: NDArray[np.float64]) -> NDArray[np.float64]:
    """Apply the sRGB transfer curve to linear-light channels, clipping to 0..1.

    Args:
        linear: Linear channels, of any shape.

    Returns:
        sRGB channels in 0..1 of the same shape.
    """
    values = np.clip(np.asarray(linear, dtype=np.float64), 0.0, 1.0)
    return np.where(values <= 0.0031308, values * 12.92, 1.055 * values ** (1 / 2.4) - 0.055)


def to_oklab(colour: str) -> NDArray[np.float64]:
    """Convert a hex colour to OKLab (lightness, a, b), a space where distance matches perceived difference.

    Args:
        colour: A hex colour.

    Returns:
        Three floats; lightness is about 0 for black and 1 for white.

    Examples:
        >>> round(float(to_oklab("#FFFFFF")[0]), 3)
        1.0
    """
    return LMS_TO_OKLAB @ np.cbrt(LINEAR_RGB_TO_LMS @ to_linear(hex_to_rgb(colour)))


def from_oklab(lab: NDArray[np.float64]) -> str:
    """Convert OKLab to a hex colour, clipping colours outside the sRGB range.

    Args:
        lab: Three floats (lightness, a, b).

    Returns:
        The hex colour.

    Examples:
        >>> from_oklab(to_oklab("#0369A1"))
        '#0369A1'
    """
    linear = LMS_TO_LINEAR_RGB @ ((OKLAB_TO_LMS_ROOTS @ np.asarray(lab, dtype=np.float64)) ** 3)
    return rgb_to_hex(from_linear(linear))
