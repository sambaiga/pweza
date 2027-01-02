"""Keep the tick labels of a matplotlib figure from running into each other: rotate category names, thin the rest."""

import itertools
from typing import Any

ROTATION = 90
MAX_STRIDE = 6


def overlapping(texts: list[Any], renderer: Any) -> bool:
    """Whether any two neighbouring tick labels touch, measured as drawn.

    Args:
        texts: The visible tick labels of one axis, in any order.
        renderer: The renderer of the figure.

    Returns:
        True when a label starts before its left neighbour ends.
    """
    boxes = sorted((text.get_window_extent(renderer) for text in texts), key=lambda box: box.x0)
    return any(right.x0 < left.x1 for left, right in itertools.pairwise(boxes))


def shown_labels(axes: Any) -> list[Any]:
    """The tick labels of the horizontal axis that carry text.

    Args:
        axes: The axes.

    Returns:
        The labels with text, in tick order.
    """
    return [label for label in axes.get_xticklabels() if label.get_text() and label.get_visible()]


def is_named(axes: Any) -> bool:
    """Whether the horizontal ticks are names of categories, which must all stay, and not numbers or dates.

    Categories sit one unit apart and are written with letters; years, counts and dates are not.

    Args:
        axes: The axes.

    Returns:
        True when the ticks are consecutive positions with text that has letters.
    """
    positions = [float(tick) for tick in axes.get_xticks()]
    spaced = len(positions) > 1 and all(abs(right - left - 1.0) < 1e-9 for left, right in itertools.pairwise(positions))
    return spaced and any(character.isalpha() for label in shown_labels(axes) for character in label.get_text())


def thin(axes: Any, renderer: Any) -> None:
    """Hide every second, third, and so on tick label until none touch, the first always kept.

    Args:
        axes: The axes.
        renderer: The renderer of the figure.
    """
    labels = shown_labels(axes)
    for stride in range(2, MAX_STRIDE + 1):
        for position, label in enumerate(labels):
            label.set_visible(position % stride == 0)
        if not overlapping(shown_labels(axes), renderer):
            return


def make_room(figure: Any, axes: Any, renderer: Any) -> None:
    """Raise the bottom margin so that rotated labels and the axis title stay inside the figure.

    Args:
        figure: The figure.
        axes: The axes.
        renderer: The renderer of the figure.
    """
    lowest = min(artist.get_window_extent(renderer).y0 for artist in [*axes.get_xticklabels(), axes.xaxis.label])
    missing = -lowest / figure.bbox.height
    if missing > 0:
        figure.subplots_adjust(bottom=figure.subplotpars.bottom + missing + 0.01)


def fit_tick_labels(figure: Any) -> None:
    """Rotate the names of categories that overlap, and thin the numbers and dates that overlap.

    Args:
        figure: A figure that is drawn and not yet saved; every axes is checked.
    """
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    renderer = FigureCanvasAgg(figure).get_renderer()
    for axes in figure.axes:
        labels = shown_labels(axes)
        if len(labels) < 2 or not overlapping(labels, renderer):
            continue
        if is_named(axes):
            for label in labels:
                label.set_rotation(ROTATION)
                label.set_ha("center")
            make_room(figure, axes, renderer)
        else:
            thin(axes, renderer)
