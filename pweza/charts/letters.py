"""The geometry of the letter-value boxes of the strip chart: nested boxes that narrow towards the tails."""

import pandas as pd

from pweza.summaries import letter_values

CENTRE_SHARE = 0.25  # share of white in the fill of the box of the quartiles, the darkest
TAIL_SHARE = 0.75  # share of white in the fill of the last box, the palest


def letter_rectangles(dots: pd.DataFrame, half_width: float) -> pd.DataFrame:
    """The nested boxes of each group of observations: widest for the quartiles, narrower for each level into the tails.

    Args:
        dots: The observations, with ``centre`` (where the group sits on the horizontal axis), ``group`` and ``y``.
        half_width: Half the width of the box of the quartiles, in category units.

    Returns:
        One row for each group and level with ``centre``, ``group``, ``level``, ``low``, ``high``, ``median``,
        ``left``, ``right`` and ``share`` (the share of white in the fill, more for the outer levels).

    Examples:
        >>> dots = pd.DataFrame({"centre": 1.0, "group": "", "y": range(1, 129)})
        >>> boxes = letter_rectangles(dots, 0.3)
        >>> boxes["level"].tolist(), boxes["right"].round(3).tolist()
        ([1, 2, 3, 4], [1.3, 1.225, 1.15, 1.075])
    """
    summary = letter_values(dots, "centre", "y")
    depth = summary.groupby("centre")["level"].transform("max")
    widths = half_width * (depth - summary["level"] + 1) / depth
    share = CENTRE_SHARE + (TAIL_SHARE - CENTRE_SHARE) * (summary["level"] - 1) / (depth - 1).clip(lower=1)
    groups = dots.drop_duplicates("centre").set_index("centre")["group"]
    return summary.assign(
        group=summary["centre"].map(groups),
        left=summary["centre"] - widths,
        right=summary["centre"] + widths,
        share=share,
    )


def outliers(dots: pd.DataFrame, rectangles: pd.DataFrame) -> pd.DataFrame:
    """The observations beyond the outermost box of their group.

    Args:
        dots: The observations, with ``centre`` and ``y``.
        rectangles: The boxes of :func:`letter_rectangles`.

    Returns:
        The rows of ``dots`` that lie below the lowest edge or above the highest edge of their group.
    """
    edges = rectangles.groupby("centre").agg(low=("low", "min"), high=("high", "max"))
    joined = dots.join(edges, on="centre")
    return dots[(joined["y"] < joined["low"]) | (joined["y"] > joined["high"])]
