"""Figure sizes by the page they are made for, in inches, so a chart never needs a hand-picked width."""

from pweza.choices import SIZE_NAMES
from pweza.errors import UnknownChoiceError

GOLDEN = 0.618
SIZES: dict[str, tuple[float, float]] = {
    "column": (6.30, round(6.30 * GOLDEN, 2)),  # one text column of a thesis or book page
    "half": (3.05, round(3.05 * GOLDEN, 2)),  # two panels side by side
    "slide": (10.0, 5.0),  # a presentation slide body
    "phone": (3.90, 3.20),  # a 390 px wide screen, where labels must stay legible
}


def figure_size(name: str) -> tuple[float, float]:
    """The width and height in inches of a named size.

    Args:
        name: ``"column"``, ``"half"``, ``"slide"`` or ``"phone"``.

    Returns:
        Width and height in inches.

    Raises:
        UnknownChoiceError: If ``name`` is not a size.

    Examples:
        >>> figure_size("column")
        (6.3, 3.89)
    """
    if name not in SIZES:
        raise UnknownChoiceError("size", name, SIZE_NAMES)
    return SIZES[name]
