"""Write ``pweza/brand/tokens.py`` from the kinyonga brand file, the single source of the family's colours.

Run ``uv run python scripts/sync_brand.py`` after the brand file changes. With ``--check`` it only compares and
exits with 1 when the committed module is out of date. The brand file is found through ``--brand`` or the
``KINYONGA_BRAND`` environment variable, and defaults to the sibling kinyonga clone.
"""

import argparse
import os
from pathlib import Path
import sys

import yaml

TARGET = Path(__file__).resolve().parents[1] / "pweza" / "brand" / "tokens.py"
DEFAULT_BRAND = Path(__file__).resolve().parents[2] / "kinyonga" / "brand" / "brand.yml"
HEADER = '"""Colour tokens of the standard preset, generated from the kinyonga brand file: do not edit by hand."""\n'
#: The tokens pweza uses; the brand file holds many more that only documents need.
REQUIRED_TOKENS = (
    "white", "ink", "ink-2", "slate", "slate-light", "rule", "panel", "blue", "blue-deep", "blue-soft", "orange",
    "orange-ink", "orange-soft", "danger", "figure-sky", "figure-band", "figure-orange-light", "figure-rust",
    "figure-grey", "figure-grey-dark",
)  # fmt: skip


def read_tokens(brand: Path) -> dict[str, str]:
    """Read the wanted colour tokens from a brand file.

    Args:
        brand: Path of ``brand.yml``.

    Returns:
        Token name to upper-case hex colour, in the order of ``REQUIRED_TOKENS``.

    Raises:
        KeyError: If a wanted token is missing from the brand palette.
    """
    palette = yaml.safe_load(brand.read_text(encoding="utf-8"))["color"]["palette"]
    missing = [name for name in REQUIRED_TOKENS if name not in palette]
    if missing:
        raise KeyError(f"brand palette lacks: {', '.join(missing)}")
    return {name: str(palette[name]).upper() for name in REQUIRED_TOKENS}


def render(tokens: dict[str, str]) -> str:
    """Render the tokens as the source of ``pweza/brand/tokens.py``.

    Args:
        tokens: Token name to hex colour.

    Returns:
        The module text.
    """
    lines = [HEADER, "TOKENS: dict[str, str] = {"]
    lines += [f'    "{name}": "{value}",' for name, value in tokens.items()]
    lines.append("}\n")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Write the module, or with ``--check`` compare it.

    Args:
        argv: Command-line arguments; ``sys.argv`` when omitted.

    Returns:
        0 on success, 1 when ``--check`` finds the module out of date.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--brand", type=Path, default=Path(os.environ.get("KINYONGA_BRAND", DEFAULT_BRAND)))
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args(argv)
    text = render(read_tokens(arguments.brand))
    if arguments.check:
        current = TARGET.read_text(encoding="utf-8") if TARGET.exists() else ""
        if current != text:
            print(f"{TARGET} is out of date: run scripts/sync_brand.py")
            return 1
        return 0
    TARGET.write_text(text, encoding="utf-8")
    print(f"wrote {TARGET}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
