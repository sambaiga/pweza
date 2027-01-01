"""Preview a figure as it looks in greyscale and to a viewer with a colour-vision deficiency."""

from collections.abc import Sequence
from pathlib import Path
import tempfile
from typing import Any

import numpy as np

from pweza.choices import VISIONS
from pweza.colour.vision import simulate_image
from pweza.errors import EngineNotInstalledError, UnknownChoiceError


def preview(figure: Any, path: str | Path, *, visions: Sequence[str] = VISIONS, dpi: int = 100) -> dict[str, Path]:
    """Write one PNG file for each way of seeing a figure, next to each other in a folder or beside ``path``.

    A figure whose groups cannot be told apart in the greyscale file needs a texture, a label or another colour; the
    files are for looking at, so check them by eye as well as with :mod:`pweza.lint`.

    Args:
        figure: What a chart returned.
        path: The file name without the views, for example ``"figures/load.png"``; the views are written as
            ``load-greyscale.png``, ``load-protanopia.png`` and so on in the same folder.
        visions: The views to write, from ``"greyscale"``, ``"protanopia"``, ``"deuteranopia"`` and ``"tritanopia"``.
        dpi: Resolution of a figure drawn by matplotlib or plotnine.

    Returns:
        The file written for each view.

    Raises:
        UnknownChoiceError: If a view is not one of the four.
        EngineNotInstalledError: If pillow is not installed; ``pip install 'pweza[export]'``.
    """
    unknown = [name for name in visions if name not in VISIONS]
    if unknown:
        raise UnknownChoiceError("vision", unknown[0], VISIONS)
    try:
        from PIL import Image
    except ImportError as error:
        raise EngineNotInstalledError("pillow", "export") from error
    from pweza.export import save

    target = Path(path)
    with tempfile.TemporaryDirectory() as folder:
        original = save(figure, Path(folder) / "original.png", dpi=dpi, lint=False)
        with Image.open(original) as image:
            pixels = np.asarray(image.convert("RGBA"))
    written = {}
    target.parent.mkdir(parents=True, exist_ok=True)
    for vision in visions:
        file = target.with_name(f"{target.stem}-{vision}.png")
        Image.fromarray(simulate_image(pixels, vision)).save(file)
        written[vision] = file
    return written
