"""Move the text labels of a matplotlib figure apart so that none overlaps another or a point."""

from typing import Any

from pweza.errors import EngineNotInstalledError, UnsupportedFeatureError


def repel(figure: Any, *, iterations: int = 100) -> Any:
    """Move apart the labels written on the axes of a matplotlib figure, and draw a thin line to each one moved.

    The labels are the texts that the chart wrote on its axes, such as the names of groups in a scatter chart or the
    labels at the ends of lines; the titles, the ticks and the legend keep their places. The figure is changed in
    place and returned.

    Args:
        figure: A matplotlib figure, for example ``pw.scatter(..., backend="matplotlib")``.
        iterations: The most steps the search takes.

    Returns:
        The same figure.

    Raises:
        EngineNotInstalledError: If adjustText is not installed; ``pip install 'pweza[labels]'``.
        UnsupportedFeatureError: If ``figure`` is not a matplotlib figure.
    """
    try:
        from adjustText import adjust_text
    except ImportError as error:
        raise EngineNotInstalledError("adjustText", "labels") from error
    if not hasattr(figure, "axes") or not hasattr(figure, "canvas"):
        raise UnsupportedFeatureError("repel works on a matplotlib figure; draw the chart with backend='matplotlib'")
    for axes in figure.axes:
        texts = list(axes.texts)
        if len(texts) > 1:
            adjust_text(
                texts,
                ax=axes,
                expand=(1.15, 1.3),
                max_move=None,
                iter_lim=iterations,
                arrowprops={"arrowstyle": "-", "lw": 0.4, "color": "#888888"},
            )
    return figure
