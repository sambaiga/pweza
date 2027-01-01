"""Names that several modules share: the engines, the sizes, the colour scales and the colour-vision kinds."""

from typing import Literal, get_args

type Backend = Literal["letsplot", "plotnine", "matplotlib"]
type SizeName = Literal["column", "two_thirds", "half", "third", "slide", "phone"]
type ScaleName = Literal["sequential", "diverging", "worst_best", "coverage"]
type Deficiency = Literal["protanopia", "deuteranopia", "tritanopia"]

BACKENDS: tuple[str, ...] = get_args(Backend.__value__)
HALOS: tuple[str, ...] = ("box", "native")
SIZE_NAMES: tuple[str, ...] = get_args(SizeName.__value__)
SCALE_NAMES: tuple[str, ...] = get_args(ScaleName.__value__)
DEFICIENCIES: tuple[str, ...] = get_args(Deficiency.__value__)
VISIONS: tuple[str, ...] = ("greyscale", *DEFICIENCIES)

PICTOGRAM_NAMES = ("crates", "factory", "warehouse", "shop", "house", "solar-house", "transformer", "people", "car")
