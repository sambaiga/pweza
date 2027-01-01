"""The typefaces that ship with pweza, and their registration with matplotlib."""

from functools import cache
from pathlib import Path

FONT_DIRECTORY = Path(__file__).parent / "fonts"
EMPHASIS_WEIGHT = "semibold"  # shipped for every family: diagram labels and titles are set in it
FAMILIES = {
    "Libre Franklin": "body text and labels of the standard preset",
    "Jost": "headings and panel tags of the standard preset",
    "Inter": "body text and labels of the pweza preset",
    "Poppins": "headings of the pweza preset",
}


def font_files() -> list[Path]:
    """The font files bundled with pweza, in name order.

    Returns:
        One path for each ``.ttf`` or ``.otf`` file.

    Examples:
        >>> sorted(path.name for path in font_files())[0]
        'Inter-Regular.otf'
    """
    return sorted([*FONT_DIRECTORY.glob("*.ttf"), *FONT_DIRECTORY.glob("*.otf")])


@cache
def register_typefaces() -> int:
    """Make the bundled fonts known to matplotlib, once per process.

    Adding a font only adds a family name to matplotlib's font list; no rc parameter changes, so the fonts of the
    caller's own figures are untouched.

    Returns:
        The number of files registered.

    Raises:
        EngineNotInstalledError: If matplotlib is not installed.

    Examples:
        >>> register_typefaces() >= 7
        True
    """
    from pweza.errors import EngineNotInstalledError

    try:
        from matplotlib import font_manager
    except ImportError as error:
        raise EngineNotInstalledError("matplotlib", "matplotlib") from error
    files = font_files()
    for path in files:
        font_manager.fontManager.addfont(str(path))
    return len(files)
