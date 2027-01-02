"""The matplotlib engine: the family style as rc parameters, and figures that never touch pyplot's global state."""

from collections.abc import Generator, Sequence
from contextlib import contextmanager
from typing import Any

from pweza.engines.grammar import Titles
from pweza.engines.latex import escape_figure, latex_figure_class, latex_parameters
from pweza.engines.tickfit import fit_tick_labels
from pweza.errors import EngineNotInstalledError
from pweza.labels import LABEL_OFFSET
from pweza.settings import current_latex
from pweza.sizes import Panel
from pweza.style import Style
from pweza.typefaces import EMPHASIS_WEIGHT, register_typefaces

try:
    from matplotlib import font_manager, rcParams
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure
except ImportError as error:
    raise EngineNotInstalledError("matplotlib", "matplotlib") from error


#: matplotlib's point-sized lines look thinner than the grammar engines' lines of the same numeric width.
LINE_WIDTH_SCALE = 1.5
SUBTITLE_GAP = 3.0  # points between the plotting area and the subtitle
SUBTITLE_PAD = 17.0  # points between the plotting area and the title when a subtitle sits between them
SOURCE_GAP = 4.0  # points between the bottom edge and the source line


def installed_families(style: Style) -> list[str]:
    """The style's font and fallbacks that matplotlib can find, so a missing font is skipped quietly.

    Args:
        style: The style whose fonts to look up.

    Returns:
        The first installed family alone; the generic ``"sans-serif"`` when none is installed.

    Examples:
        >>> from pweza.palette import OCEAN
        >>> installed_families(Style(name="x", palette=OCEAN, font="No Such Font", fallback=()))
        ['sans-serif']
    """
    return available_families(style.font, style)


def heading_families(style: Style) -> list[str]:
    """The style's heading font and fallbacks that matplotlib can find.

    Args:
        style: The style whose fonts to look up.

    Returns:
        The first installed family alone; the generic ``"sans-serif"`` when none is installed.

    Examples:
        >>> from pweza.style import OCEAN_STYLE
        >>> heading_families(OCEAN_STYLE)[0]
        'Jost'
    """
    return available_families(style.heading_font, style)


def available_families(first: str, style: Style) -> list[str]:
    """One font and the style's fallbacks that matplotlib can find, after registering the bundled fonts.

    Args:
        first: The preferred family.
        style: The style whose fallbacks follow.

    Returns:
        The first installed family alone; the generic ``"sans-serif"`` when none is installed.
    """
    register_typefaces()
    known = {entry.name for entry in font_manager.fontManager.ttflist}
    wanted = [name for name in (first, *style.fallback) if name != "sans-serif"]
    chosen = next((name for name in wanted if name in known), None)
    return [chosen] if chosen else ["sans-serif"]


def rc_parameters(style: Style) -> dict[str, Any]:
    """The matplotlib rc parameters that draw a style.

    Args:
        style: The style to draw.

    Returns:
        Parameter names and values, for ``matplotlib.rc_context``.
    """
    palette = style.palette
    return {
        "figure.facecolor": palette.background,
        "axes.facecolor": palette.background,
        "axes.edgecolor": palette.grey,
        "axes.labelcolor": palette.ink,
        "axes.titlecolor": palette.ink,
        "axes.titleweight": EMPHASIS_WEIGHT,
        "axes.titlelocation": "left",
        "axes.titlesize": style.title_size,
        "axes.linewidth": style.context_width,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "xtick.major.size": 0.0,  # no tick marks, as in the grammar engines' minimal theme
        "ytick.major.size": 0.0,
        "xtick.major.pad": 4.0,
        "ytick.major.pad": 4.0,
        "xtick.major.width": style.context_width,
        "ytick.major.width": style.context_width,
        "axes.labelsize": style.label_size,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": style.grid,
        "axes.axisbelow": True,
        "grid.color": palette.rule,
        "grid.linewidth": 0.6,
        "xtick.color": palette.grey_dark,
        "ytick.color": palette.grey_dark,
        "xtick.labelsize": style.label_size,
        "ytick.labelsize": style.label_size,
        "legend.frameon": False,
        "legend.fontsize": style.note_size,
        "text.color": palette.ink,
        "lines.linewidth": style.line_width * LINE_WIDTH_SCALE,
        "font.family": installed_families(style),
    }


def new_figure(width: float, height: float, latex_parameters: dict[str, Any] | None = None) -> tuple[Figure, Axes]:
    """A figure with one axes, owned by the caller and not registered with pyplot.

    Args:
        width: Width in inches.
        height: Height in inches.
        latex_parameters: The rc parameters that LaTeX sets the text with; the figure then keeps them whenever it is
            drawn or saved. Omit for an ordinary figure.

    Returns:
        The figure and its axes.
    """
    if latex_parameters:
        figure = latex_figure_class()(figsize=(width, height), parameters=latex_parameters)
    else:
        figure = Figure(figsize=(width, height))
    return figure, figure.subplots()


@contextmanager
def styled_figure(
    style: Style, width: float, height: float, shape: Panel | None = None
) -> Generator[tuple[Figure, Axes]]:
    """A new figure and axes drawn under the style's rc parameters, which are restored on exit.

    Args:
        style: The style to draw.
        width: Width in inches.
        height: Height in inches.
        shape: The margins of the plotting area; matplotlib places the axes there, so the plot keeps its aspect.

    Yields:
        The figure and its axes; the figure stays valid after the block.
    """
    from matplotlib import rc_context

    extra, typeset = latex_parameters(current_latex())
    parameters = rc_parameters(style) | extra
    with rc_context(parameters):  # ty: ignore[invalid-argument-type] - the stubs type rc keys as a literal union
        figure, axes = new_figure(width, height, parameters if typeset else None)
        if shape is not None:
            figure.subplots_adjust(left=shape.left, right=1 - shape.right, bottom=shape.bottom, top=1 - shape.top)
        yield figure, axes
        if typeset:
            escape_figure(figure)
        fit_tick_labels(figure)


def set_value_ticks(axes: Axes, limits: Any, *, horizontal: bool = False) -> None:
    """Set the ticks of the value axis, with their text when a format was asked for.

    Args:
        axes: The axes.
        limits: The :class:`pweza.axes.AxisLimits` of the axis.
        horizontal: Whether the value axis is the horizontal one.
    """
    ticks, labels = list(limits.ticks), list(limits.labels)
    if horizontal:
        axes.set_xticks(ticks, labels or None)
    else:
        axes.set_yticks(ticks, labels or None)


def reference_line(
    axes: Axes, style: Style, value: float, *, horizontal: bool = True, label: str | None = None
) -> None:
    """Draw a dotted reference line in the grey of the style, behind the data.

    Args:
        axes: The axes.
        style: The style whose grey and hairline width draw it.
        value: The height of a horizontal line, or the position of a vertical one.
        horizontal: Whether the line runs across the axes.
        label: The legend entry, if any.
    """
    draw = axes.axhline if horizontal else axes.axvline
    draw(value, color=style.palette.grey_dark, linestyle=":", linewidth=style.context_width, label=label, zorder=1)


def legend_below(axes: Axes, columns: int, drop: float = 3.9) -> None:
    """Put the legend under the axes in a single row, as the other engines do.

    Args:
        axes: The axes whose labelled artists are listed.
        columns: Number of legend columns, normally the number of entries.
        drop: Distance in points under the axes, which clears the tick labels and the axis title.
    """
    from matplotlib.font_manager import FontProperties
    from matplotlib.transforms import ScaledTranslation

    size = FontProperties(size=rcParams["axes.labelsize"]).get_size_in_points()  # a name such as "medium" too
    below = axes.transAxes + ScaledTranslation(0, -drop * size / 72, axes.figure.dpi_scale_trans)
    axes.legend(loc="upper center", bbox_to_anchor=(0.5, 0), bbox_transform=below, ncol=columns)


def end_labels(axes: Axes, labels: Sequence[Any], right: Any, style: Style) -> None:
    """Write direct labels just right of the last points, with a white halo, and leave room for them.

    Args:
        axes: The axes to label.
        labels: Objects with ``text``, ``x``, ``y`` and ``colour``.
        right: The horizontal position the axis is extended to, so the labels are not clipped.
        style: The style whose label size, font and background set the text.
    """
    from matplotlib.patheffects import withStroke
    from matplotlib.transforms import ScaledTranslation

    left, data_right = axes.get_xlim()
    ticks = [tick for tick in axes.get_xticks() if left <= tick <= data_right]
    axes.set_xlim(left, right)
    axes.set_xticks(ticks)
    nudge = ScaledTranslation(LABEL_OFFSET / 72, 0, axes.figure.dpi_scale_trans)
    for label in labels:
        axes.text(
            label.x,
            label.y,
            label.text,
            color=label.colour,
            fontsize=style.label_size,
            ha="left",
            va="center",
            transform=axes.transData + nudge,
            path_effects=[withStroke(linewidth=2.0, foreground=style.palette.background)],
            clip_on=False,
        )


def apply_titles(axes: Axes, titles: Titles, style: Style) -> None:
    """Write the figure title and the axis titles; an empty axis title is left out.

    Args:
        axes: The axes to label.
        titles: The titles to write.
        style: The style whose heading font sets the figure title.
    """
    axes.set_xlabel(titles.horizontal)
    axes.set_ylabel(titles.vertical)
    if titles.title:
        axes.set_title(titles.title, fontfamily=heading_families(style), pad=SUBTITLE_PAD if titles.subtitle else None)
    if titles.subtitle:
        from matplotlib.transforms import ScaledTranslation

        above = axes.transAxes + ScaledTranslation(0, SUBTITLE_GAP / 72, axes.figure.dpi_scale_trans)
        axes.text(
            0,
            1,
            titles.subtitle,
            transform=above,
            ha="left",
            va="bottom",
            color=style.palette.grey_dark,
            fontsize=style.label_size,
        )
    if titles.source:
        figure = axes.get_figure(root=True)
        if figure is None:
            return
        figure.text(
            axes.get_position().x0,
            SOURCE_GAP / 72 / figure.get_figheight(),
            f"Source: {titles.source}",
            ha="left",
            va="bottom",
            color=style.palette.grey_dark,
            fontsize=style.note_size,
        )
