"""A style: the palette, fonts and sizes of every figure, and the presets that name them."""

from dataclasses import dataclass, replace

from pweza.errors import UnknownChoiceError
from pweza.palette import BOOK, PWEZA, Palette


@dataclass(frozen=True, slots=True)
class Style:
    """Everything a chart reads to look like the family.

    Attributes:
        name: The preset's name.
        palette: Colours by role.
        font: Font family of body text, labels and ticks.
        heading_font: Font family of titles and panel tags.
        fallback: Fonts tried when ``font`` is not installed, in order.
        base_size: Size in points of tick and legend text.
        title_size: Size in points of titles.
        line_width: Width in points of data lines.
        subject_width: Width in points of the one subject line of a panel.
        second_width: Width in points of a second series, drawn dashed.
        context_width: Width in points of references, hairlines and axes.
        point_size: Diameter in points of data points.
        grid: Whether axes draw grid lines; the family draws none.
    """

    name: str
    palette: Palette
    font: str = "Libre Franklin"
    heading_font: str = "Jost"
    fallback: tuple[str, ...] = ("Helvetica Neue", "Arial", "sans-serif")
    base_size: float = 10.0
    title_size: float = 12.0
    line_width: float = 1.0
    subject_width: float = 1.7
    second_width: float = 0.85
    context_width: float = 0.5
    point_size: float = 3.0
    grid: bool = False

    def __post_init__(self) -> None:
        """Check that sizes are positive.

        Raises:
            ValueError: If a size or width is not positive.
        """
        for field in (
            "base_size",
            "title_size",
            "line_width",
            "subject_width",
            "second_width",
            "context_width",
            "point_size",
        ):
            if getattr(self, field) <= 0:
                raise ValueError(f"{field} must be positive, got {getattr(self, field)}")

    def modified(self, **changes: object) -> "Style":
        """A copy with some fields changed, leaving this style as it is.

        Args:
            **changes: Field names and their new values.

        Returns:
            The new style.

        Raises:
            TypeError: If a name is not a field of the style.

        Examples:
            >>> from pweza.style import BOOK_STYLE
            >>> BOOK_STYLE.modified(base_size=12.0).base_size
            12.0
        """
        return replace(self, **changes)  # type: ignore[arg-type]


BOOK_STYLE = Style(name="book", palette=BOOK)
PWEZA_STYLE = Style(name="pweza", palette=PWEZA, font="Inter", heading_font="Poppins")
PRESETS: dict[str, Style] = {style.name: style for style in (BOOK_STYLE, PWEZA_STYLE)}


def preset(name: str) -> Style:
    """The preset style of a name.

    Args:
        name: ``"book"`` or ``"pweza"``.

    Returns:
        The style.

    Raises:
        UnknownChoiceError: If ``name`` is not a preset.

    Examples:
        >>> preset("book").palette.subject
        '#0369A1'
    """
    if name not in PRESETS:
        raise UnknownChoiceError("style", name, tuple(PRESETS))
    return PRESETS[name]
