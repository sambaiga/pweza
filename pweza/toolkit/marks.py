"""Marks on the axes of a user's own figure: a reference line, a labelled extreme, bold text and a legend below."""

from typing import Any

from pweza.settings import current_style
from pweza.style import Style


def reference_line(
    axes: Any, value: float, label: str | None = None, *, horizontal: bool = True, style: Style | None = None
) -> None:
    """Draw a dotted reference line, such as a nominal level or zero, in the grey of the style behind the data.

    Args:
        axes: The axes.
        value: The height of a horizontal line, or the position of a vertical one.
        label: The legend entry, if any.
        horizontal: Whether the line runs across the axes.
        style: The style; the current style when omitted.
    """
    from pweza.engines.pyplot import reference_line as draw

    draw(axes, style or current_style(), value, horizontal=horizontal, label=label)


def annotate_extremum(
    axes: Any, x: float, y: float, label: str, *, colour: str | None = None, style: Style | None = None
) -> None:
    """Mark a point, such as the best setting, with a ring and a label above it in ink with a white halo.

    Args:
        axes: The axes.
        x: Horizontal position of the point.
        y: Vertical position of the point.
        label: The text.
        colour: The colour of the ring; the highlight of the style when omitted.
        style: The style; the current style when omitted.
    """
    from matplotlib.patheffects import withStroke

    chosen = style or current_style()
    axes.plot(
        [x],
        [y],
        marker="o",
        markersize=chosen.point_size * 2.2,
        markerfacecolor="none",
        linestyle="none",
        markeredgecolor=colour or chosen.palette.highlight,
        markeredgewidth=chosen.subject_width,
        zorder=4,
    )
    axes.annotate(
        label,
        (x, y),
        xytext=(0, chosen.point_size * 4),
        textcoords="offset points",
        ha="center",
        color=chosen.palette.ink,
        fontsize=chosen.note_size,
        path_effects=[withStroke(linewidth=2, foreground=chosen.palette.background)],
        zorder=5,
    )


def bold(text: str) -> dict[str, Any]:
    """The arguments that set ``text`` in bold under LaTeX and under matplotlib's own renderer.

    Args:
        text: The text.

    Returns:
        ``{"s": ...}`` with ``fontweight`` when LaTeX is off, for ``Axes.text(x, y, **bold(text))``.
    """
    from matplotlib import rcParams

    return {"s": rf"\textbf{{{text}}}"} if rcParams["text.usetex"] else {"s": text, "fontweight": "bold"}


def fit_ticks(figure: Any) -> None:
    """Keep the tick labels of a finished figure from touching: rotate crowded names and thin crowded numbers or dates.

    The charts of pweza do this for themselves; call it on a figure of your own before saving it.

    Args:
        figure: The matplotlib figure.
    """
    from pweza.engines.tickfit import fit_tick_labels

    fit_tick_labels(figure)


def legend_below(axes: Any, columns: int | None = None) -> None:
    """Put the legend in one row under the axes, clear of the tick labels and the axis title.

    Args:
        axes: The axes whose labelled artists are listed.
        columns: The number of columns; one for each entry when omitted.
    """
    from pweza.engines.pyplot import legend_below as place

    handles, _ = axes.get_legend_handles_labels()
    place(axes, columns or max(len(handles), 1))
