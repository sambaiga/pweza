"""Contrast and lightness: the measures behind "readable on white" and "separate in greyscale"."""

import numpy as np

from pweza.colour.convert import from_oklab, hex_to_rgb, to_linear, to_oklab

LUMINANCE_WEIGHTS = np.array([0.2126, 0.7152, 0.0722])


def luminance(colour: str) -> float:
    """Relative luminance of a colour, as WCAG defines it (0 for black, 1 for white).

    Args:
        colour: A hex colour.

    Returns:
        The luminance.

    Examples:
        >>> luminance("#FFFFFF")
        1.0
    """
    return float(LUMINANCE_WEIGHTS @ to_linear(hex_to_rgb(colour)))


def contrast_ratio(first: str, second: str) -> float:
    """WCAG contrast ratio of two colours, from 1 (identical) to 21 (black on white).

    Args:
        first: A hex colour.
        second: A hex colour.

    Returns:
        The ratio; symmetric in its arguments.

    Examples:
        >>> round(contrast_ratio("#000000", "#FFFFFF"), 1)
        21.0
    """
    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def lightness(colour: str) -> float:
    """CIE L* of a colour (0 black, 100 white): the grey a greyscale print would show.

    Args:
        colour: A hex colour.

    Returns:
        L* between 0 and 100.

    Examples:
        >>> round(lightness("#FFFFFF"))
        100
    """
    relative_luminance = luminance(colour)
    if relative_luminance > 0.008856:
        return float(116 * np.cbrt(relative_luminance) - 16)
    return float(903.3 * relative_luminance)


def darken_to_contrast(colour: str, background: str, minimum: float) -> str:
    """Darken a colour, keeping its hue, until it reaches a contrast ratio on a background.

    Use it to make a colour usable as text (4.5) or as a mark (3.0) on white. A colour that already passes is
    returned unchanged. The background must be lighter than the colour will become.

    Args:
        colour: A hex colour.
        background: The hex colour it will be drawn on.
        minimum: The contrast ratio to reach, at most 21.

    Returns:
        The darkened colour, or ``colour`` itself when it already passes.

    Raises:
        ValueError: If no colour darker than the given one reaches the minimum.

    Examples:
        >>> contrast_ratio(darken_to_contrast("#81B4D0", "#FFFFFF", 4.5), "#FFFFFF") >= 4.5
        True
    """
    lab = to_oklab(colour)
    result = colour.upper()
    while contrast_ratio(result, background) < minimum:
        lab[0] -= 0.005
        if lab[0] <= 0:
            raise ValueError(f"no darker shade of {colour} reaches {minimum}:1 on {background}")
        result = from_oklab(lab)
    return result


def lighten_to_contrast(colour: str, background: str, minimum: float) -> str:
    """Lighten a colour, keeping its hue, until it reaches a contrast ratio on a dark background.

    The counterpart of ``darken_to_contrast`` for a dark surface. A colour that already passes is returned unchanged.

    Args:
        colour: A hex colour.
        background: The hex colour it will be drawn on; it must be darker than the colour will become.
        minimum: The contrast ratio to reach, at most 21.

    Returns:
        The lightened colour, or ``colour`` itself when it already passes.

    Raises:
        ValueError: If no lighter colour reaches the minimum.

    Examples:
        >>> contrast_ratio(lighten_to_contrast("#1D5E82", "#0F172A", 4.5), "#0F172A") >= 4.5
        True
    """
    lab = to_oklab(colour)
    result = colour.upper()
    while contrast_ratio(result, background) < minimum:
        lab[0] += 0.005
        if lab[0] >= 1:
            raise ValueError(f"no lighter shade of {colour} reaches {minimum}:1 on {background}")
        result = from_oklab(lab)
    return result
