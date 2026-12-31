"""Write the colour tokens of the documentation stylesheet from the pweza palette.

``uv run python scripts/branding/write_css_tokens.py`` rewrites the block between the ``tokens:start`` and
``tokens:end`` markers of ``docs/_static/css/pweza.css``; ``--check`` only compares and exits with 1 on a difference.
"""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from branding.logos import BRIGHT, SLATE, SLATE_ON_DARK
from pweza.colour import shade, tint
from pweza.palette import PWEZA

STYLESHEET = Path(__file__).resolve().parents[2] / "docs" / "_static" / "css" / "pweza.css"
START, END = "/* tokens:start */", "/* tokens:end */"


def render_tokens() -> str:
    """The CSS custom properties for the light and the dark theme.

    Returns:
        The text between the markers, markers included.
    """
    light = {
        "primary": PWEZA.subject,
        "primary-deep": shade(PWEZA.subject, 0.25),
        "primary-tint": tint(PWEZA.subject, 0.92),
        "accent": PWEZA.support,
        "highlight": PWEZA.highlight,
        "highlight-deep": PWEZA.highlight_dark,
        "ink": PWEZA.ink,
        "slate": SLATE,
        "border": PWEZA.rule,
        "surface": PWEZA.background,
        "white": PWEZA.background,
    }
    dark = {
        "primary": BRIGHT,
        "primary-deep": tint(BRIGHT, 0.35),
        "primary-tint": "rgba(74, 188, 188, 0.12)",
        "accent": BRIGHT,
        "highlight": PWEZA.highlight,
        "highlight-deep": tint(PWEZA.highlight, 0.3),
        "ink": "#E2E8F0",
        "slate": SLATE_ON_DARK,
        "border": "rgba(74, 188, 188, 0.28)",
        "surface": "#0F172A",
        "white": "#0F172A",
    }
    lines = [START, ":root {"]
    lines += [f"  --pw-{name}: {value};" for name, value in light.items()]
    lines += ["}", 'html[data-theme="dark"] {']
    lines += [f"  --pw-{name}: {value};" for name, value in dark.items()]
    lines += ["}", END]
    return "\n".join(lines)


def replace_block(text: str, block: str) -> str:
    """Replace the marked block of a stylesheet.

    Args:
        text: The stylesheet.
        block: The new block, markers included.

    Returns:
        The stylesheet with the block replaced.

    Raises:
        ValueError: If a marker is missing.
    """
    if START not in text or END not in text:
        raise ValueError(f"the stylesheet needs the markers {START} and {END}")
    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    return head + block + tail


def main(argv: list[str] | None = None) -> int:
    """Write the tokens, or with ``--check`` compare them.

    Args:
        argv: Command-line arguments; ``sys.argv`` when omitted.

    Returns:
        0 on success, 1 when ``--check`` finds the stylesheet out of date.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args(argv)
    current = STYLESHEET.read_text(encoding="utf-8")
    updated = replace_block(current, render_tokens())
    if arguments.check:
        if updated != current:
            print("pweza.css tokens are out of date: run scripts/branding/write_css_tokens.py")
            return 1
        return 0
    STYLESHEET.write_text(updated, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
