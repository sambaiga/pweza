"""Colour maths: conversions, contrast, colour-vision simulation and ramps. Depends only on numpy."""

from pweza.colour.contrast import contrast_ratio, darken_to_contrast, lighten_to_contrast, lightness, luminance
from pweza.colour.convert import check_hex, from_oklab, to_oklab
from pweza.colour.ramps import blend, diverging, ramp, sample, sequential, shade, tint
from pweza.colour.vision import colour_distance, simulate, smallest_distance

__all__ = [
    "blend",
    "check_hex",
    "colour_distance",
    "contrast_ratio",
    "darken_to_contrast",
    "diverging",
    "from_oklab",
    "lighten_to_contrast",
    "lightness",
    "luminance",
    "ramp",
    "sample",
    "sequential",
    "shade",
    "simulate",
    "smallest_distance",
    "tint",
    "to_oklab",
]
