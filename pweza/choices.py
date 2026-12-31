"""Names that several modules share: the engines, the size names and the colour-vision kinds."""

from typing import Literal, get_args

Backend = Literal["letsplot", "plotnine", "matplotlib"]
SizeName = Literal["column", "half", "slide", "phone"]
Deficiency = Literal["protanopia", "deuteranopia", "tritanopia"]

BACKENDS: tuple[str, ...] = get_args(Backend)
SIZE_NAMES: tuple[str, ...] = get_args(SizeName)
DEFICIENCIES: tuple[str, ...] = get_args(Deficiency)
