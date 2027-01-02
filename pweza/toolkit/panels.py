"""Figures authored at the size they will be printed, so that the type is not scaled afterwards."""

from typing import Any

from pweza.sizes import GOLDEN, TEXT_WIDTH


def golden_height(width: float) -> float:
    """The height of a panel of the given width in the golden ratio.

    Args:
        width: Width in inches.

    Returns:
        Height in inches.

    Examples:
        >>> golden_height(10.0)
        6.18
    """
    return width * GOLDEN


def panel_size(fraction: float = 0.48, aspect: float = GOLDEN, text_width: float = TEXT_WIDTH) -> tuple[float, float]:
    """The size of a panel that fills a share of the text width.

    Args:
        fraction: Share of the text width: 0.48 for two panels side by side, 0.31 for three, 1.0 for one.
        aspect: Height over width.
        text_width: Width of the text column in inches.

    Returns:
        ``(width, height)`` in inches, for ``figsize``.

    Examples:
        >>> panel_size(0.5, 0.5, text_width=6.0)
        (3.0, 1.5)
    """
    width = text_width * fraction
    return width, width * aspect


def new_panel(fraction: float = 0.48, aspect: float = GOLDEN, text_width: float = TEXT_WIDTH) -> tuple[Any, Any]:
    """A figure with one axes at the size of a panel; call ``configure`` or use ``styled`` first for the style.

    The figure is not registered with pyplot, so it is not shown by ``plt.show``; save it with ``pw.save``.

    Args:
        fraction: Share of the text width.
        aspect: Height over width.
        text_width: Width of the text column in inches.

    Returns:
        The figure and its axes.
    """
    from pweza.engines.pyplot import new_figure

    return new_figure(*panel_size(fraction, aspect, text_width))
