"""Block diagrams as reusable components.

``components`` and ``flow_layout``/``stack_layout`` are pure data and need no drawing library. Drawing uses
matplotlib (``pip install 'pweza[matplotlib]'``) and works on any axes whose data units are inches, so another
library can place a diagram inside its own figure.
"""

from typing import Any

from pweza.diagrams.components import Block, Layout, Link

__all__ = [
    "Block",
    "Canvas",
    "Layout",
    "Link",
    "canvas",
    "draw_icon",
    "draw_layout",
    "flow",
    "flow_layout",
    "icon",
    "icon_names",
    "stack",
    "stack_layout",
]

DRAWING = {
    "Canvas": "sheet",
    "canvas": "sheet",
    "draw_icon": "icons",
    "draw_layout": "shapes",
    "icon": "icons",
    "icon_names": "icons",
    "flow": "builders",
    "flow_layout": "arrange",
    "stack": "builders",
    "stack_layout": "arrange",
}


def __getattr__(name: str) -> Any:
    """Load the drawing code on first use, so the layout components import without matplotlib.

    Args:
        name: The attribute asked for.

    Returns:
        The function or class of that name.

    Raises:
        AttributeError: For any other name.
    """
    if name in DRAWING:
        from importlib import import_module

        return getattr(import_module(f"pweza.diagrams.{DRAWING[name]}"), name)
    raise AttributeError(f"module 'pweza.diagrams' has no attribute {name!r}")
