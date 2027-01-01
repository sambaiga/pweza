"""Draw several layouts stacked on one figure, each under its own heading."""

from collections.abc import Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from pweza.diagrams.components import Layout
from pweza.diagrams.rendering import Sketch, render
from pweza.diagrams.stacking import stack_layouts
from pweza.style import Style


def compose(
    layouts: Sequence[Layout],
    *,
    gap: float = 0.15,
    sketches: Sequence[Sketch | None] = (),
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw several layouts stacked from the top down on one figure, each under its own heading.

    Args:
        layouts: The layouts from the top, for example ``chain_layout(...)`` and ``progression_layout(...)``.
        gap: Space between two parts, inches.
        sketches: One function for each region of the stacked layout, in order, or ``None`` to leave it empty.
        axes: An existing axes to draw onto instead of a new figure.
        origin: Lower left corner of the diagram on ``axes``, in the axes' units.
        scale: Axes units in one inch.
        style: A style or preset name; the current style when ``None``.

    Returns:
        The axes when ``axes`` was given, otherwise a matplotlib figure not registered with pyplot.

    Raises:
        ValueError: If no layout is given.

    Examples:
        >>> type(compose([Layout((), (), 2.0, 1.0), Layout((), (), 2.0, 1.0, "Second")])).__name__
        'Figure'
    """
    layout = stack_layouts(layouts, gap=gap)
    return render(layout, style=style, axes=axes, origin=origin, scale=scale, sketches=sketches)
