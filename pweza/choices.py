"""Names that several modules share: the engines, the size names and the colour-vision kinds."""

from typing import Literal, get_args

type Backend = Literal["letsplot", "plotnine", "matplotlib"]
type SizeName = Literal["column", "two_thirds", "half", "third", "slide", "phone"]
type Deficiency = Literal["protanopia", "deuteranopia", "tritanopia"]

BACKENDS: tuple[str, ...] = get_args(Backend.__value__)
SIZE_NAMES: tuple[str, ...] = get_args(SizeName.__value__)
DEFICIENCIES: tuple[str, ...] = get_args(Deficiency.__value__)
