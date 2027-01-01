"""Write every logo file into ``assets/logo``: ``uv run python scripts/branding/make_logos.py``.

The SVG files are deterministic (text outlined, a fixed hash salt, no date), so a file in the repository equals
what this script produces; ``--check`` compares them and exits with 1 when one has drifted.
"""

import argparse
import io
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from matplotlib import rcParams
from matplotlib.figure import Figure
from PIL import Image

from branding.logos import MONO_INK, MONO_WHITE, ON_DARK, ON_LIGHT, icon_figure, lockup, social_card, stacked

ASSETS = Path(__file__).resolve().parents[2] / "assets" / "logo"
FAVICON_SIZES = (16, 24, 32, 48)

rcParams["svg.fonttype"] = "path"
rcParams["svg.hashsalt"] = "pweza"


def svg_bytes(figure: Figure) -> bytes:
    """The figure as a deterministic SVG.

    Args:
        figure: The figure to write.

    Returns:
        The SVG document, with trailing whitespace removed so the repository hooks leave it unchanged.
    """
    buffer = io.BytesIO()
    figure.savefig(buffer, format="svg", transparent=True, metadata={"Date": None})
    lines = buffer.getvalue().decode("utf-8").splitlines()
    return ("\n".join(line.rstrip() for line in lines) + "\n").encode("utf-8")


def png_image(figure: Figure, transparent: bool = True) -> Image.Image:
    """The figure as a PIL image.

    Args:
        figure: The figure to render.
        transparent: Whether the background stays transparent.

    Returns:
        An RGBA image.
    """
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=figure.dpi, transparent=transparent)
    return Image.open(io.BytesIO(buffer.getvalue())).convert("RGBA")


def build() -> dict[str, bytes]:
    """Every deterministic logo file, by file name.

    Returns:
        File name to content.
    """
    files = {
        "icon.svg": svg_bytes(icon_figure(ON_LIGHT)),
        "icon-dark.svg": svg_bytes(icon_figure(ON_DARK)),
        "icon-small.svg": svg_bytes(icon_figure(ON_LIGHT, "small")),
        "favicon.svg": svg_bytes(icon_figure(ON_LIGHT, "small")),
        "mono-ink.svg": svg_bytes(icon_figure(MONO_INK)),
        "mono-white.svg": svg_bytes(icon_figure(MONO_WHITE)),
        "logo.svg": svg_bytes(lockup(dark=False)),
        "logo-dark.svg": svg_bytes(lockup(dark=True)),
        "logo-stacked.svg": svg_bytes(stacked(dark=False)),
        "logo-stacked-dark.svg": svg_bytes(stacked(dark=True)),
    }
    for name, figure in (("icon-512.png", icon_figure(ON_LIGHT, pixels=512)), ("social-card.png", social_card())):
        buffer = io.BytesIO()
        png_image(figure, transparent=name != "social-card.png").save(buffer, format="PNG")
        files[name] = buffer.getvalue()
    icons = [png_image(icon_figure(ON_LIGHT, "small", pixels=size)) for size in FAVICON_SIZES]
    buffer = io.BytesIO()
    icons[-1].save(buffer, format="ICO", sizes=[(size, size) for size in FAVICON_SIZES], append_images=icons[:-1])
    files["favicon.ico"] = buffer.getvalue()
    return files


def main(argv: list[str] | None = None) -> int:
    """Write the logo files, or with ``--check`` compare them.

    Args:
        argv: Command-line arguments; ``sys.argv`` when omitted.

    Returns:
        0 on success, 1 when ``--check`` finds a file that differs.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the SVG files with the committed ones")
    arguments = parser.parse_args(argv)
    files = build()
    if arguments.check:
        stale = [
            name for name, content in files.items() if name.endswith(".svg") and (ASSETS / name).read_bytes() != content
        ]
        for name in stale:
            print(f"{name} is out of date: run scripts/branding/make_logos.py")
        return 1 if stale else 0
    ASSETS.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (ASSETS / name).write_bytes(content)
        print(f"wrote {ASSETS / name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
