"""Brackets between two bars of a bar chart, each with a label such as a p-value, stacked where they overlap."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import pandas as pd

GAP = 0.02  # the space between a bar and the bracket over it, as a share of the tallest bar
STEP = 0.11  # the distance between stacked brackets, as a share of the tallest bar
LABEL_LIFT = 0.04  # how far the label sits above its bracket, as a share of the tallest bar


@dataclass(frozen=True, slots=True)
class BracketLayout:
    """Where the brackets of a bar chart go.

    Attributes:
        segments: One row per line, with ``x``, ``xend``, ``y`` and ``yend`` in category positions counted from 1.
        labels: One row per bracket, with ``x``, ``y`` and ``text``.
        top: The height of the highest label, so that the axis can make room for it.
    """

    segments: pd.DataFrame
    labels: pd.DataFrame
    top: float


def layout_brackets(
    tops: Mapping[str, float], categories: Sequence[str], brackets: Sequence[tuple[str, str, str]]
) -> BracketLayout:
    """Place each bracket above the bars it spans, above any bracket it overlaps.

    Args:
        tops: The height of the highest mark of each category, its bar or the end of its error bar.
        categories: The categories from left to right.
        brackets: Each ``(first, second, label)``, naming two categories and the text to write over the bracket.

    Returns:
        The lines and labels to draw, and the height that the axis must reach.

    Raises:
        ValueError: If a bracket names a category that is not drawn or joins a category to itself.

    Examples:
        >>> layout = layout_brackets({"a": 2.0, "b": 3.0}, ["a", "b"], [("a", "b", "p = 0.01")])
        >>> layout.labels["text"].tolist()
        ['p = 0.01']
    """
    scale = max(tops.values())
    position = {name: number for number, name in enumerate(categories, start=1)}
    placed: list[tuple[int, int, float]] = []
    lines: list[dict[str, float]] = []
    labels: list[dict[str, float | str]] = []
    label_heights: list[float] = []
    for first, second, text in brackets:
        for name in (first, second):
            if name not in position:
                raise ValueError(
                    f"a bracket names {name!r}, which is not a category; the categories are {list(categories)}"
                )
        if first == second:
            raise ValueError(f"a bracket joins two categories, but {first!r} is named twice")
        left, right = sorted((position[first], position[second]))
        spanned = [tops[name] for name in categories[left - 1 : right]]
        clear = max(
            [max(spanned) + GAP * scale]
            + [height + STEP * scale for a, b, height in placed if a <= right and left <= b]
        )
        placed.append((left, right, clear))
        for start, end, low, high in (
            (left, left, tops[categories[left - 1]] + GAP * scale, clear),
            (left, right, clear, clear),
            (right, right, clear, tops[categories[right - 1]] + GAP * scale),
        ):
            lines.append({"x": start, "xend": end, "y": low, "yend": high})
        label_heights.append(clear + LABEL_LIFT * scale)
        labels.append({"x": (left + right) / 2, "y": label_heights[-1], "text": text})
    return BracketLayout(pd.DataFrame(lines), pd.DataFrame(labels), max(label_heights) + LABEL_LIFT * scale)
