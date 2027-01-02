"""Put the style of pweza on matplotlib itself, for a user's own figures: for a whole session or for one block."""

from collections.abc import Generator
from contextlib import contextmanager
from typing import Any

from pweza.engines.latex import latex_parameters
from pweza.settings import current_latex, resolve
from pweza.style import Style


def session_parameters(style: str | Style | None, latex: bool | None) -> dict[str, Any]:
    """The matplotlib rc parameters of a style, with LaTeX text when it is asked for and installed.

    Args:
        style: A preset name or a ``Style``; the current style when omitted.
        latex: Whether LaTeX sets the text; the setting of ``pw.use`` when omitted.

    Returns:
        Parameter names and values for ``matplotlib.rcParams``.
    """
    from pweza.engines.pyplot import rc_parameters

    chosen, _ = resolve(style, "matplotlib")
    extra, _ = latex_parameters(current_latex() if latex is None else latex)
    return rc_parameters(chosen) | extra


def configure(style: str | Style | None = None, *, latex: bool | None = None) -> None:
    """Set the matplotlib defaults to the style, for every figure made afterwards in this process.

    Args:
        style: A preset name or a ``Style``; the current style when omitted.
        latex: Set the text in LaTeX; the setting of ``pw.use`` when omitted.

    Raises:
        UnknownChoiceError: If ``style`` is not a preset.
    """
    from matplotlib import rcParams

    rcParams.update(session_parameters(style, latex))  # ty: ignore[no-matching-overload] - rc keys are a literal union


@contextmanager
def styled(style: str | Style | None = None, *, latex: bool | None = None) -> Generator[None]:
    """Use the style for the matplotlib figures made inside a ``with`` block, then restore the defaults.

    Args:
        style: A preset name or a ``Style``; the current style when omitted.
        latex: Set the text in LaTeX; the setting of ``pw.use`` when omitted.

    Yields:
        Nothing.

    Raises:
        UnknownChoiceError: If ``style`` is not a preset.
    """
    from matplotlib import rc_context

    with rc_context(session_parameters(style, latex)):  # ty: ignore[invalid-argument-type] - rc keys are a literal union
        yield


def use_file_backend() -> None:
    """Draw to files and not to a window, as a script or a server must: matplotlib's ``Agg`` backend."""
    import matplotlib

    matplotlib.use("Agg")
