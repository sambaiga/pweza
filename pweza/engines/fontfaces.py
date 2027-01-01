"""Make the bundled typefaces visible to lets-plot output, which names fonts but does not carry them.

matplotlib and plotnine draw text from the font files that pweza registers, so their output is the same on every
machine. lets-plot writes only a font family name into its SVG and leaves the lookup to the viewer or to
fontconfig, so on a machine without the family installed it fell back to a generic sans-serif: the title was not in
the heading font and the axis titles were not in the label font. Two functions close that gap: ``embed_fonts`` puts
the glyphs a figure uses into its SVG as ``@font-face`` rules, and ``fontconfig_file`` lets the PNG and PDF export
find the bundled files.
"""

import base64
from functools import cache
import io
import os
from pathlib import Path
import re
import tempfile

from pweza.typefaces import EMPHASIS_WEIGHT, FONT_DIRECTORY

RULE_PATTERN = re.compile(r"font-weight:\s*(\w+);.*?font-family:\s*([^;]+);", re.DOTALL)
TEXT_PATTERN = re.compile(r">([^<>]+)<")
WEIGHT_FILES = {"normal": "Regular", "bold": "SemiBold"}
SYSTEM_CONFIGURATIONS = tuple(
    Path(name)
    for name in ("/etc/fonts/fonts.conf", "/opt/homebrew/etc/fonts/fonts.conf", "/usr/local/etc/fonts/fonts.conf")
)
EMPHASIS_NAME = {"semibold": "SemiBold"}[EMPHASIS_WEIGHT]


def bundled_file(family: str, weight: str) -> Path | None:
    """The bundled file of a family in a CSS weight.

    Args:
        family: A family name such as ``"Libre Franklin"``.
        weight: ``"normal"`` or ``"bold"``; bold is the semibold file that every family ships.

    Returns:
        The font file, or ``None`` when the family is not bundled.

    Examples:
        >>> bundled_file("Jost", "bold").name
        'Jost-SemiBold.ttf'
        >>> bundled_file("Arial", "normal") is None
        True
    """
    name = family.strip().strip("'\"").replace(" ", "")
    suffix = EMPHASIS_NAME if weight == "bold" else WEIGHT_FILES.get(weight, "Regular")
    for candidate in sorted(FONT_DIRECTORY.glob(f"{name}-{suffix}.*")):
        return candidate
    return None


def subset_face(path: Path, characters: str) -> bytes:
    """A font file reduced to the glyphs of some characters, as WOFF data.

    Args:
        path: The font file.
        characters: The characters the figure draws.

    Returns:
        The subset font in WOFF format.
    """
    from fontTools import subset
    from fontTools.ttLib import TTFont

    options = subset.Options(flavor="woff", layout_features=["kern", "liga"], notdef_outline=True)
    font = TTFont(str(path))
    subsetter = subset.Subsetter(options)
    subsetter.populate(text=characters)
    subsetter.subset(font)
    font.flavor = "woff"
    buffer = io.BytesIO()
    font.save(buffer)
    return buffer.getvalue()


def embed_fonts(svg: str) -> str:
    """Add the bundled fonts a lets-plot SVG uses to the file as ``@font-face`` rules.

    Only the glyphs the figure draws are embedded, so a figure grows by a few kilobytes. A family that is not
    bundled is left to the viewer.

    Args:
        svg: The SVG text written by lets-plot.

    Returns:
        The SVG text with a ``<style>`` element of font faces after the opening tag; unchanged when no bundled family
        is used.

    Examples:
        >>> embed_fonts("<svg><text>plain</text></svg>")
        '<svg><text>plain</text></svg>'
    """
    used = {(family.strip().strip("'\""), weight) for weight, family in RULE_PATTERN.findall(svg)}
    characters = "".join(sorted({character for text in TEXT_PATTERN.findall(svg) for character in text}))
    rules = []
    for family, weight in sorted(used):
        path = bundled_file(family, weight)
        if path is None:
            continue
        data = base64.b64encode(subset_face(path, characters or "0")).decode("ascii")
        css_weight = 700 if weight == "bold" else 400
        rules.append(
            f"@font-face{{font-family:'{family}';font-weight:{css_weight};src:url(data:font/woff;base64,{data})}}"
        )
    opening = re.search(r"<svg\b[^>]*>", svg)
    if not rules or opening is None:
        return svg
    return svg[: opening.end()] + "<style>" + "".join(rules) + "</style>" + svg[opening.end() :]


@cache
def fontconfig_file() -> Path:
    """A fontconfig file that adds the bundled fonts to the system ones, written once per process.

    Returns:
        The path of the file, in a temporary folder that also holds fontconfig's cache.
    """
    folder = Path(tempfile.mkdtemp(prefix="pweza-fonts-"))
    system = next((path for path in SYSTEM_CONFIGURATIONS if path.exists()), None)
    include = f'<include ignore_missing="yes">{system}</include>' if system else ""
    path = folder / "fonts.conf"
    path.write_text(
        '<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig>'
        f"{include}<dir>{FONT_DIRECTORY}</dir><cachedir>{folder / 'cache'}</cachedir></fontconfig>",
        encoding="utf-8",
    )
    return path


def use_bundled_fonts() -> None:
    """Point fontconfig at the bundled fonts for this process, unless the caller has chosen a file already."""
    os.environ.setdefault("FONTCONFIG_FILE", str(fontconfig_file()))
