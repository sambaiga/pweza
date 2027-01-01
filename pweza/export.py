"""Saving a figure of any engine to a file, by one function."""

from html import escape
from pathlib import Path
import re
from typing import Any
import warnings

from pweza.errors import UnsupportedFeatureError
from pweza.settings import current_halo

DEFAULT_DPI = 200
LETSPLOT_SCALE = 2


def save(
    figure: Any,
    path: str | Path,
    *,
    dpi: int = DEFAULT_DPI,
    alt: str | None = None,
    lint: bool = True,
    provenance: bool | dict[str, str] = False,
) -> Path:
    """Save a figure made by any chart function; the file type follows the extension.

    PNG output of a lets-plot figure needs the ``export`` extra: ``pip install 'pweza[export]'``.

    Args:
        figure: What a chart returned: a lets-plot plot, a plotnine ``ggplot`` or a matplotlib ``Figure``.
        path: The file to write: ``.png``, ``.svg`` or ``.pdf``.
        dpi: Resolution of bitmap output.
        alt: A text for readers who cannot see the figure, written into an SVG file as its title and description.
        lint: Warn about a broken rule of the figure standard (text under 7 pt, low contrast) before writing; see
            :mod:`pweza.lint`.
        provenance: Write into a PNG or SVG file which pweza and engine drew it; a dictionary adds the author's own
            entries, such as the data file and its version. Read them back with :func:`pweza.provenance.read`.

    Returns:
        The path written.

    Raises:
        TypeError: If ``figure`` is not from a supported engine.
        ValueError: If ``provenance`` is asked for on a file that is not PNG or SVG.
    """
    target = Path(path)
    if lint:
        from pweza.lint import lint as find

        for finding in find(figure):
            warnings.warn(f"{target.name}: {finding.rule}: {finding.message}", stacklevel=2)
    target.parent.mkdir(parents=True, exist_ok=True)
    engine = type(figure).__module__.split(".")[0]
    if engine == "lets_plot":
        from lets_plot import ggsave

        from pweza.engines.fontfaces import embed_fonts, use_bundled_fonts

        use_bundled_fonts()
        try:
            ggsave(figure, filename=target.name, path=str(target.parent), scale=LETSPLOT_SCALE)
        except Exception as error:
            if current_halo() == "native" and target.suffix.lower() != ".svg":
                raise UnsupportedFeatureError(
                    "the native halo cannot be exported to " + target.suffix + "; save an SVG file or use halo='box'"
                ) from error
            raise
        if target.suffix.lower() == ".svg":
            target.write_text(embed_fonts(target.read_text(encoding="utf-8")), encoding="utf-8")
    elif engine == "plotnine":
        figure.save(target, dpi=dpi, verbose=False)
    elif engine == "matplotlib":
        figure.savefig(target, dpi=dpi, bbox_inches="tight")
    else:
        raise TypeError(f"cannot save a {type(figure).__name__}; pass what a pweza chart returned")
    if alt and target.suffix.lower() == ".svg":
        add_alt_text(target, alt)
    if provenance:
        from pweza.provenance import embed, record

        embed(target, record(figure, provenance if isinstance(provenance, dict) else None))
    return target


def add_alt_text(path: Path, alt: str) -> None:
    """Write an alt text into an SVG file as its ``<title>`` and ``<desc>``, which screen readers announce.

    Args:
        path: The SVG file.
        alt: The text.

    Raises:
        ValueError: If the file has no ``<svg>`` element.
    """
    text = path.read_text(encoding="utf-8")
    opening = re.search(r"<svg\b[^>]*>", text)
    if opening is None:
        raise ValueError(f"{path} is not an SVG file")
    safe = escape(alt)
    path.write_text(
        text[: opening.end()] + f"<title>{safe}</title><desc>{safe}</desc>" + text[opening.end() :], encoding="utf-8"
    )
