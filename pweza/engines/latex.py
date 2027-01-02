"""Set the text of a matplotlib figure in LaTeX when TeX is installed, else in Computer Modern mathtext."""

from functools import cache
import os
from pathlib import Path
import shutil
from typing import Any
import warnings

from pweza.labels import tex_safe

TEX_DIRECTORIES = ("/Library/TeX/texbin", "/usr/texbin", "/usr/local/bin")
TEX_PROGRAMS = ("latex", "dvipng", "gs")
PREAMBLE = r"\usepackage{amsmath,amssymb}"
FALLBACK_MESSAGE = (
    "LaTeX was asked for but latex, dvipng and ghostscript are not all installed; the figure uses matplotlib's "
    "Computer Modern mathtext instead. Install TeX Live or MacTeX to set the text in LaTeX."
)


warned: dict[str, bool] = {}


def find_tex() -> bool:
    """Whether latex, dvipng and ghostscript can be run, looking in the usual TeX folders when the path lacks them.

    Returns:
        True when matplotlib can set text with ``text.usetex``. A folder that holds ``latex`` is appended to
        ``PATH`` of this process, so that matplotlib finds the programs it calls.
    """
    if shutil.which("latex") is None:
        folder = next((name for name in TEX_DIRECTORIES if (Path(name) / "latex").exists()), None)
        if folder is not None:
            os.environ["PATH"] = os.environ.get("PATH", "") + os.pathsep + folder
    return all(shutil.which(program) is not None for program in TEX_PROGRAMS)


def warn_of_fallback() -> None:
    """Warn once per process that LaTeX is missing and mathtext is used."""
    if not warned.get("fallback"):
        warned["fallback"] = True
        warnings.warn(FALLBACK_MESSAGE, stacklevel=4)


def latex_parameters(requested: bool) -> tuple[dict[str, Any], bool]:
    """The matplotlib rc parameters for the text of a figure, and whether LaTeX sets it.

    Args:
        requested: Whether LaTeX was asked for with ``use(latex=True)``.

    Returns:
        The parameters to add to the style's, empty when LaTeX was not asked for, and whether LaTeX (and not
        mathtext) sets the text. A missing TeX installation gives the mathtext parameters and one warning.
    """
    if not requested:
        return {}, False
    serif = {"font.family": "serif", "axes.formatter.use_mathtext": True}
    if find_tex():
        typeset = {
            "text.usetex": True,
            "text.latex.preamble": PREAMBLE,
            "pgf.texsystem": "pdflatex",
            "pgf.rcfonts": False,
            "pgf.preamble": PREAMBLE,
        }
        return {**serif, "font.serif": ["Computer Modern Roman"], **typeset}, True
    warn_of_fallback()
    bundled = {"font.serif": ["cmr10", "DejaVu Serif"], "mathtext.fontset": "cm", "axes.unicode_minus": False}
    return {**serif, **bundled}, False


def escape_axis(axis: Any) -> None:
    """Escape the tick text of an axis for LaTeX, whatever formatter writes it.

    Args:
        axis: A matplotlib ``XAxis`` or ``YAxis``.
    """
    from matplotlib.ticker import Formatter

    class Escaping(Formatter):
        """The formatter of an axis, with its text escaped for LaTeX."""

        def __init__(self, inner: Formatter) -> None:
            """Wrap a formatter.

            Args:
                inner: The formatter that writes the text.
            """
            self.inner = inner

        def set_locs(self, locs: Any) -> None:
            """Pass the tick positions on, as a scalar formatter needs them to choose its digits.

            Args:
                locs: The positions.
            """
            self.inner.set_locs(locs)

        def __call__(self, x: float, pos: int | None = None) -> str:
            """The escaped text of one tick.

            Args:
                x: The position.
                pos: The index of the tick.

            Returns:
                The text.
            """
            return tex_safe(self.inner(x, pos))

        def get_offset(self) -> str:
            """The offset text of the axis, escaped.

            Returns:
                The text.
            """
            return tex_safe(self.inner.get_offset())

    axis.set_major_formatter(Escaping(axis.get_major_formatter()))


def escape_figure(figure: Any) -> None:
    """Escape every piece of text of a drawn figure, and the tick text of its axes, for LaTeX.

    Args:
        figure: The figure; text that holds a pair of dollar signs is kept as the author's math.
    """
    from matplotlib.text import Text

    for axes in figure.axes:
        escape_axis(axes.xaxis)
        escape_axis(axes.yaxis)
    for text in figure.findobj(Text):
        if text.get_text():
            text.set_text(tex_safe(text.get_text()))


@cache
def latex_figure_class() -> type:
    """The figure class whose every draw and save uses the LaTeX parameters it was made with.

    Returns:
        A subclass of ``matplotlib.figure.Figure`` with a ``parameters`` attribute; drawing inside its own rc context
        keeps the LaTeX text when the figure is shown or saved later, to PNG, PDF or PGF.
    """
    from matplotlib import rc_context
    from matplotlib.figure import Figure

    class LatexFigure(Figure):
        """A figure that draws and saves with the rc parameters that made it."""

        def __init__(self, *arguments: Any, parameters: dict[str, Any], **keywords: Any) -> None:
            """Make the figure.

            Args:
                *arguments: Those of ``Figure``.
                parameters: The rc parameters to draw and save with.
                **keywords: Those of ``Figure``.
            """
            super().__init__(*arguments, **keywords)
            self.parameters = parameters

        def draw(self, renderer: Any) -> None:
            """Draw the figure with the LaTeX parameters in force.

            Args:
                renderer: The renderer.
            """
            with rc_context(self.parameters):  # ty: ignore[invalid-argument-type] - the stubs type rc keys as a literal union
                super().draw(renderer)

    LatexFigure.__module__ = "matplotlib.figure"  # so that save, lint and provenance treat it as a matplotlib figure
    return LatexFigure
