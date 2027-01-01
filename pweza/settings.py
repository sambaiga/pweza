"""The current style and backend: set once with ``use``, changed for a block with ``using``."""

from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar
import os

from pweza.choices import BACKENDS
from pweza.errors import UnknownChoiceError
from pweza.style import STANDARD_STYLE, Style, preset

DEFAULT_BACKEND = "letsplot"
ENVIRONMENT_VARIABLE = "PWEZA_BACKEND"

style_variable: ContextVar[Style] = ContextVar("pweza_style", default=STANDARD_STYLE)
backend_variable: ContextVar[str | None] = ContextVar("pweza_backend", default=None)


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


def current_style() -> Style:
    """The style in force.

    Returns:
        The style set by ``use`` or ``using``, else the standard style.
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


def use(style: str | Style | None = None, *, backend: str | None = None) -> None:
    """Set the style and engine for everything drawn afterwards in this context.

    Args:
        style: A preset name or a ``Style``; unchanged when omitted.
        backend: An engine name; unchanged when omitted.

    Raises:
        UnknownChoiceError: If a name is not a preset or an engine; nothing is changed then.

    Examples:
        >>> use("pweza", backend="plotnine")
        >>> current_backend()
        'plotnine'
        >>> reset()
    """
    chosen_style = preset(style) if isinstance(style, str) else style
    chosen_backend = check_backend(backend) if backend is not None else None
    if chosen_style is not None:
        style_variable.set(chosen_style)
    if chosen_backend is not None:
        backend_variable.set(chosen_backend)


def reset() -> None:
    """Return to the standard style and the default engine."""
    style_variable.set(STANDARD_STYLE)
    backend_variable.set(None)


@contextmanager
def using(style: str | Style | None = None, *, backend: str | None = None) -> Generator[None]:
    """Change the style and engine inside a ``with`` block, and restore them afterwards.

    Args:
        style: A preset name or a ``Style``; unchanged when omitted.
        backend: An engine name; unchanged when omitted.

    Yields:
        Nothing; the settings are in force inside the block.

    Raises:
        UnknownChoiceError: If a name is not a preset or an engine.
    """
    chosen_style = preset(style) if isinstance(style, str) else style
    chosen_backend = check_backend(backend) if backend is not None else None
    style_token = style_variable.set(chosen_style or current_style())
    backend_token = backend_variable.set(chosen_backend or backend_variable.get())
    try:
        yield
    finally:
        backend_variable.reset(backend_token)
        style_variable.reset(style_token)
