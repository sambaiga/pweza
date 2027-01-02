"""The current style and backend: set once with ``use``, changed for a block with ``using``."""

from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar
import os

from pweza.choices import BACKENDS, HALOS
from pweza.errors import UnknownChoiceError
from pweza.style import OCEAN_STYLE, Style, preset

DEFAULT_BACKEND = "letsplot"
ENVIRONMENT_VARIABLE = "PWEZA_BACKEND"
DEFAULT_HALO = "box"

style_variable: ContextVar[Style] = ContextVar("pweza_style", default=OCEAN_STYLE)
backend_variable: ContextVar[str | None] = ContextVar("pweza_backend", default=None)
halo_variable: ContextVar[str] = ContextVar("pweza_halo", default=DEFAULT_HALO)
latex_variable: ContextVar[bool] = ContextVar("pweza_latex", default=False)


def check_backend(name: str) -> str:
    """Return ``name`` if it is an engine.

    Args:
        name: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``.

    Returns:
        The name.

    Raises:
        UnknownChoiceError: If ``name`` is not an engine.

    Examples:
        >>> check_backend("plotnine")
        'plotnine'
    """
    if name not in BACKENDS:
        raise UnknownChoiceError("backend", name, BACKENDS)
    return name


def check_halo(name: str) -> str:
    """Return ``name`` if it is a kind of halo.

    Args:
        name: ``"box"`` or ``"native"``.

    Returns:
        The name.

    Raises:
        UnknownChoiceError: If ``name`` is not a kind of halo.

    Examples:
        >>> check_halo("box")
        'box'
    """
    if name not in HALOS:
        raise UnknownChoiceError("halo", name, HALOS)
    return name


def current_halo() -> str:
    """How lets-plot keeps direct labels legible over lines: ``"box"`` (default) or ``"native"``.

    Returns:
        ``"box"`` for a nearly opaque label box, which exports to every file type, or ``"native"`` for an outline round
        the letters, which lets-plot draws in SVG and in a notebook but cannot export to PNG.
    """
    return halo_variable.get()


def current_latex() -> bool:
    """Whether matplotlib figures set their text in LaTeX, as asked with ``use(latex=True)``.

    Returns:
        True when LaTeX was asked for; whether it is installed is decided when a figure is drawn.
    """
    return latex_variable.get()


def current_style() -> Style:
    """The style in force.

    Returns:
        The style set by ``use`` or ``using``, else the ocean style.
    """
    return style_variable.get()


def current_backend() -> str:
    """The engine in force: ``use``, else ``PWEZA_BACKEND``, else lets-plot.

    Returns:
        The engine name.

    Raises:
        UnknownChoiceError: If the environment variable holds something that is not an engine.
    """
    chosen = backend_variable.get() or os.environ.get(ENVIRONMENT_VARIABLE) or DEFAULT_BACKEND
    return check_backend(chosen)


def resolve(style: str | Style | None = None, backend: str | None = None) -> tuple[Style, str]:
    """The style and engine for one chart: the arguments of the call, else the current settings.

    Args:
        style: A preset name or a ``Style``; the current style when omitted.
        backend: An engine name; the current engine when omitted.

    Returns:
        The style and the engine name.

    Raises:
        UnknownChoiceError: If a name is not a preset or an engine.

    Examples:
        >>> resolve("pweza", "plotnine")[1]
        'plotnine'
    """
    chosen_style = preset(style) if isinstance(style, str) else (style or current_style())
    chosen_backend = check_backend(backend) if backend is not None else current_backend()
    return chosen_style, chosen_backend


def use(
    style: str | Style | None = None, *, backend: str | None = None, halo: str | None = None, latex: bool | None = None
) -> None:
    """Set the style and engine for everything drawn afterwards in this context.

    Args:
        style: A preset name or a ``Style``; unchanged when omitted.
        backend: An engine name; unchanged when omitted.
        halo: ``"box"`` or ``"native"``, how lets-plot direct labels are kept legible; unchanged when omitted.
        latex: Set the text of matplotlib figures in LaTeX (Computer Modern, as in a paper), or back to the style's
            fonts; unchanged when omitted. Without a TeX installation the figures fall back to matplotlib's own
            Computer Modern mathtext, with one warning.

    Raises:
        UnknownChoiceError: If a name is not a preset, an engine or a halo; nothing is changed then.

    Examples:
        >>> use("pweza", backend="plotnine")
        >>> current_backend()
        'plotnine'
        >>> reset()
    """
    chosen_style = preset(style) if isinstance(style, str) else style
    chosen_backend = check_backend(backend) if backend is not None else None
    chosen_halo = check_halo(halo) if halo is not None else None
    if chosen_halo is not None:
        halo_variable.set(chosen_halo)
    if latex is not None:
        latex_variable.set(bool(latex))
    if chosen_style is not None:
        style_variable.set(chosen_style)
    if chosen_backend is not None:
        backend_variable.set(chosen_backend)


def reset() -> None:
    """Return to the ocean style, the default engine, the box halo and the style's own fonts."""
    style_variable.set(OCEAN_STYLE)
    backend_variable.set(None)
    halo_variable.set(DEFAULT_HALO)
    latex_variable.set(False)


@contextmanager
def using(
    style: str | Style | None = None, *, backend: str | None = None, halo: str | None = None, latex: bool | None = None
) -> Generator[None]:
    """Change the style and engine inside a ``with`` block, and restore them afterwards.

    Args:
        style: A preset name or a ``Style``; unchanged when omitted.
        backend: An engine name; unchanged when omitted.
        halo: ``"box"`` or ``"native"``; unchanged when omitted.
        latex: As in :func:`use`; unchanged when omitted.

    Yields:
        Nothing; the settings are in force inside the block.

    Raises:
        UnknownChoiceError: If a name is not a preset, an engine or a halo.
    """
    chosen_style = preset(style) if isinstance(style, str) else style
    chosen_backend = check_backend(backend) if backend is not None else None
    chosen_halo = check_halo(halo) if halo is not None else current_halo()
    halo_token = halo_variable.set(chosen_halo)
    latex_token = latex_variable.set(current_latex() if latex is None else bool(latex))
    style_token = style_variable.set(chosen_style or current_style())
    backend_token = backend_variable.set(chosen_backend or backend_variable.get())
    try:
        yield
    finally:
        backend_variable.reset(backend_token)
        style_variable.reset(style_token)
        halo_variable.reset(halo_token)
        latex_variable.reset(latex_token)
