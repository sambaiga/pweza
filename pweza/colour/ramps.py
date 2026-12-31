"""Mixing colours: tints and shades, blends in OKLab, and the ramps that scales are built from."""

from collections.abc import Sequence

import numpy as np

from pweza.colour.convert import check_hex, from_oklab, hex_to_rgb, rgb_to_hex, to_oklab


def tint(colour: str, amount: float = 0.85) -> str:
    """Mix a colour towards white: 0 keeps it, 1 gives white.

    Args:
        colour: A hex colour.
        amount: Share of white, from 0 to 1.

    Returns:
        The tinted colour.

    Raises:
        ValueError: If ``amount`` is outside 0..1.

    Examples:
        >>> tint("#000000", 0.5)
        '#808080'
    """
    if not 0.0 <= amount <= 1.0:
        raise ValueError("amount must lie between zero and one")
    return rgb_to_hex(hex_to_rgb(colour) * (1 - amount) + amount)


def shade(colour: str, amount: float = 0.3) -> str:
    """Mix a colour towards black: 0 keeps it, 1 gives black.

    Args:
        colour: A hex colour.
        amount: Share of black, from 0 to 1.

    Returns:
        The shaded colour.

    Raises:
        ValueError: If ``amount`` is outside 0..1.

    Examples:
        >>> shade("#FFFFFF", 0.5)
        '#808080'
    """
    if not 0.0 <= amount <= 1.0:
        raise ValueError("amount must lie between zero and one")
    return rgb_to_hex(hex_to_rgb(colour) * (1 - amount))


def blend(colours: Sequence[str], weights: Sequence[float] | None = None) -> str:
    """Weighted mean of colours in OKLab, so the result sits perceptually between them.

    Args:
        colours: One or more hex colours.
        weights: A non-negative weight for each colour; equal weights when omitted.

    Returns:
        The blended colour.

    Raises:
        ValueError: If there are no colours, the weights do not match, or they do not sum to a positive number.

    Examples:
        >>> blend(["#000000", "#FFFFFF"])
        '#636363'
    """
    if not colours:
        raise ValueError("at least one colour is needed")
    values = np.ones(len(colours)) if weights is None else np.asarray(weights, dtype=np.float64)
    if values.shape != (len(colours),) or (values < 0).any() or values.sum() <= 0:
        raise ValueError("weights must be non-negative, one per colour, with a positive sum")
    stacked = np.array([to_oklab(colour) for colour in colours])
    return from_oklab(values @ stacked / values.sum())


def ramp(start: str, end: str, steps: int) -> list[str]:
    """Colours evenly spaced from ``start`` to ``end`` in OKLab, both included.

    Args:
        start: First hex colour.
        end: Last hex colour.
        steps: Number of colours, at least 2.

    Returns:
        The colours in order.

    Raises:
        ValueError: If ``steps`` is below 2.

    Examples:
        >>> ramp("#000000", "#FFFFFF", 3)[0], ramp("#000000", "#FFFFFF", 3)[-1]
        ('#000000', '#FFFFFF')
    """
    if steps < 2:
        raise ValueError("steps must be at least 2")
    low, high = to_oklab(start), to_oklab(end)
    return [from_oklab(low + (high - low) * fraction) for fraction in np.linspace(0.0, 1.0, steps)]


def sequential(colour: str, steps: int = 7) -> list[str]:
    """A single-hue ramp from near white to ``colour``, monotone in lightness, for ordered values.

    Args:
        colour: The dark end, a hex colour.
        steps: Number of colours, at least 2.

    Returns:
        The colours from light to dark.

    Examples:
        >>> sequential("#0369A1", 3)[-1]
        '#0369A1'
    """
    return ramp(tint(check_hex(colour), 0.92), colour, steps)


def diverging(low: str, high: str, steps: int = 7, middle: str = "#FFFFFF") -> list[str]:
    """A ramp from ``low`` through ``middle`` to ``high`` for values with a meaningful centre.

    Args:
        low: Colour of the negative end.
        high: Colour of the positive end.
        steps: Number of colours; odd so the middle colour appears, at least 3.
        middle: Colour of the centre.

    Returns:
        The colours from ``low`` to ``high``.

    Raises:
        ValueError: If ``steps`` is below 3 or even.

    Examples:
        >>> diverging("#0369A1", "#E26029", 3)[1]
        '#FFFFFF'
    """
    if steps < 3 or steps % 2 == 0:
        raise ValueError("steps must be odd and at least 3")
    half = steps // 2 + 1
    return [*ramp(low, middle, half)[:-1], check_hex(middle), *ramp(middle, high, half)[1:]]


def sample(colours: Sequence[str], share: float) -> str:
    """The colour at a position along a scale whose anchors are spread evenly, mixed in OKLab.

    A tile of a heatmap is drawn by the engine from the same anchors, so this is the colour a reader sees there and
    the one a label on the tile must contrast with.

    Args:
        colours: The anchors of the scale, at least two.
        share: Position from 0 (first anchor) to 1 (last); values outside are clipped.

    Returns:
        The colour as a hex string.

    Raises:
        ValueError: If fewer than two anchors are given.

    Examples:
        >>> sample(["#000000", "#FFFFFF"], 0.0), sample(["#000000", "#FFFFFF"], 1.0)
        ('#000000', '#FFFFFF')
    """
    if len(colours) < 2:
        raise ValueError("a scale needs at least two colours")
    position = float(np.clip(share, 0.0, 1.0)) * (len(colours) - 1)
    index = min(int(position), len(colours) - 2)
    fraction = position - index
    low, high = to_oklab(colours[index]), to_oklab(colours[index + 1])
    return from_oklab(low + (high - low) * fraction)
