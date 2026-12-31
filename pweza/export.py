"""Saving a figure of any engine to a file, by one function."""

from pathlib import Path
from typing import Any

DEFAULT_DPI = 200
LETSPLOT_SCALE = 2


def save(figure: Any, path: str | Path, *, dpi: int = DEFAULT_DPI) -> Path:
    """Save a figure made by any chart function; the file type follows the extension.

    PNG output of a lets-plot figure needs the ``export`` extra: ``pip install 'pweza[export]'``.

    Args:
        figure: What a chart returned: a lets-plot plot, a plotnine ``ggplot`` or a matplotlib ``Figure``.
        path: The file to write: ``.png``, ``.svg`` or ``.pdf``.
        dpi: Resolution of bitmap output.

    Returns:
        The path written.

    Raises:
        TypeError: If ``figure`` is not from a supported engine.
    """
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    engine = type(figure).__module__.split(".")[0]
    if engine == "lets_plot":
        from lets_plot import ggsave

        ggsave(figure, filename=target.name, path=str(target.parent), scale=LETSPLOT_SCALE)
    elif engine == "plotnine":
        figure.save(target, dpi=dpi, verbose=False)
    elif engine == "matplotlib":
        figure.savefig(target, dpi=dpi, bbox_inches="tight")
    else:
        raise TypeError(f"cannot save a {type(figure).__name__}; pass what a pweza chart returned")
    return target
