"""The text alternatives of the documentation figures, read from the image directives of the pages."""

from pathlib import Path
import re

ENGINES = ("letsplot", "plotnine", "matplotlib")
DIRECTIVE = re.compile(r"\{image\} [./]*_static/(?:guide|gallery)/([\w-]+)\.svg\n:alt: ([^\n]+)")


def alt_texts(docs: Path) -> dict[str, str]:
    """The alternative text that each page gives a figure, by figure name.

    Args:
        docs: The documentation source folder, searched recursively for Markdown pages.

    Returns:
        Figure name to its alternative text; the first page that names a figure wins.
    """
    found: dict[str, str] = {}
    for page in sorted(docs.rglob("*.md")):
        for name, alt in DIRECTIVE.findall(page.read_text(encoding="utf-8")):
            found.setdefault(name, alt)
    return found


def alt_for(name: str, alts: dict[str, str]) -> str:
    """The alternative text of a figure: the page's text, the text of the same chart on another engine, or the name.

    Args:
        name: The figure file name without the extension.
        alts: The result of :func:`alt_texts`.

    Returns:
        A non-empty text.
    """
    if name in alts:
        return alts[name]
    stem = next((name.removesuffix(f"-{engine}") for engine in ENGINES if name.endswith(f"-{engine}")), None)
    if stem is not None:
        for engine in ENGINES:
            if f"{stem}-{engine}" in alts:
                return alts[f"{stem}-{engine}"]
    return "The pweza figure " + name.replace("-", " ")
