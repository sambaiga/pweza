"""A style: the palette, fonts and sizes of every figure, and the presets that name them."""

from dataclasses import dataclass, field, replace

from pweza.errors import UnknownChoiceError
from pweza.palette import LAGOON, NIGHT, OCEAN, PWEZA, Palette

#: Width over height of the plotting area of each kind of chart, for print figures. A line chart is wide so
#: that a trend reads at a shallow slope; a cloud of points is closer to a square; a matrix and a dumbbell take their
#: height from their rows, so they are sized separately.
DEFAULT_ASPECTS: dict[str, float] = {"line": 2.0, "bar": 1.6, "strip": 1.8, "cloud": 1.5}


@dataclass(frozen=True, slots=True)
class Style:
    """Everything a chart reads to look like the family.

    Attributes:
        name: The preset's name.
        palette: Colours by role.
        font: Font family of body text, labels and ticks.
        heading_font: Font family of titles and panel tags.
        fallback: Fonts tried when ``font`` is not installed, in order.
        base_size: Size in points of the text of diagrams and tables.
        label_size: Size in points of axis titles and tick labels, as printed at ``"column"`` width.
        note_size: Size in points of legends and annotations.
        title_size: Size in points of titles.
        aspects: Width over height of the plotting area of each kind of chart (``line``, ``bar``, ``strip``,
            ``cloud``); a chart's ``aspect`` argument overrides it.
        line_width: Width in points of data lines.
        subject_width: Width in points of the one subject line of a panel.
        second_width: Width in points of a second series; it is drawn dashed when it shares the subject colour.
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
    label_size: float = 8.0
    note_size: float = 7.0
    title_size: float = 9.5
    line_width: float = 1.0
    subject_width: float = 1.7
    second_width: float = 0.85
    context_width: float = 0.5
    point_size: float = 3.0
    grid: bool = False
    aspects: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_ASPECTS))

    def __post_init__(self) -> None:
        """Check that sizes are positive.

        Raises:
            ValueError: If a size or width is not positive.
        """
        for name in (
            "base_size",
            "label_size",
            "note_size",
            "title_size",
            "line_width",
            "subject_width",
            "second_width",
            "context_width",
            "point_size",
        ):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} must be positive, got {getattr(self, name)}")
        for kind, ratio in self.aspects.items():
            if ratio <= 0:
                raise ValueError(f"the aspect of {kind!r} must be positive, got {ratio}")

    def modified(self, **changes: object) -> "Style":
        """A copy with some fields changed, leaving this style as it is.

        Args:
            **changes: Field names and their new values.

        Returns:
            The new style.

        Raises:
            TypeError: If a name is not a field of the style.

        Examples:
            >>> from pweza.style import OCEAN_STYLE
            >>> OCEAN_STYLE.modified(base_size=12.0).base_size
            12.0
        """
        return replace(self, **changes)  # type: ignore[arg-type]

    def aspect_of(self, kind: str) -> float:
        """The width over height of the plotting area of a kind of chart: this style's, else the family's.

        Args:
            kind: ``"line"``, ``"bar"``, ``"strip"`` or ``"cloud"``.

        Returns:
            The aspect.

        Raises:
            UnknownChoiceError: If ``kind`` is not a kind of chart.

        Examples:
            >>> OCEAN_STYLE.aspect_of("line")
            2.0
        """
        if kind not in DEFAULT_ASPECTS:
            raise UnknownChoiceError("chart kind", kind, tuple(DEFAULT_ASPECTS))
        return self.aspects.get(kind, DEFAULT_ASPECTS[kind])

    def scaled(self, factor: float) -> "Style":
        """A copy whose type is ``factor`` times as large, for a figure printed larger or smaller than a page.

        Line weights stay as they are: a heavier line on a slide comes from the size, not from the scale.

        Args:
            factor: The multiplier of the type sizes; 1 returns an equal style.

        Returns:
            The scaled style.

        Raises:
            ValueError: If ``factor`` is not positive.

        Examples:
            >>> from pweza.style import OCEAN_STYLE
            >>> OCEAN_STYLE.scaled(2.0).label_size
            16.0
        """
        if factor <= 0:
            raise ValueError(f"factor must be positive, got {factor}")
        return replace(
            self,
            base_size=self.base_size * factor,
            label_size=self.label_size * factor,
            note_size=self.note_size * factor,
            title_size=self.title_size * factor,
        )


OCEAN_STYLE = Style(name="ocean", palette=OCEAN)
#: The ocean figures on a dark surface, for a dark slide or a dark page.
NIGHT_STYLE = Style(name="night", palette=NIGHT)
PWEZA_STYLE = Style(name="pweza", palette=PWEZA, font="Inter", heading_font="Poppins")
#: The journal figures: serif type at the body size of the page, a smaller legend, and a plot area a little squarer.
JOURNAL_STYLE = Style(
    name="journal",
    palette=OCEAN,
    font="Times New Roman",
    heading_font="Times New Roman",
    fallback=("DejaVu Serif", "serif"),
    label_size=10.0,
    note_size=8.0,
    title_size=10.0,
    aspects={**DEFAULT_ASPECTS, "line": 1.7},
)
#: Print figures in a deep teal, a deepened orange and a light cyan, with serif type at body size and a squarer plot.
LAGOON_STYLE = Style(
    name="lagoon",
    palette=LAGOON,
    font="Times New Roman",
    heading_font="Times New Roman",
    fallback=("DejaVu Serif", "serif"),
    label_size=10.0,
    note_size=8.0,
    title_size=10.0,
    aspects={**DEFAULT_ASPECTS, "line": 1.4, "cloud": 1.3},
)
#: Screen figures for a web page or a blog post: the ocean colours in Inter, slightly larger type, golden-ratio panels.
WEB_STYLE = Style(
    name="web",
    palette=OCEAN,
    font="Inter",
    heading_font="Inter",
    label_size=9.0,
    note_size=7.5,
    title_size=10.0,
    aspects=dict.fromkeys(DEFAULT_ASPECTS, 1.618),
)
PRESETS: dict[str, Style] = {
    style.name: style for style in (OCEAN_STYLE, NIGHT_STYLE, PWEZA_STYLE, JOURNAL_STYLE, LAGOON_STYLE, WEB_STYLE)
}


def preset(name: str) -> Style:
    """The preset style of a name.

    Args:
        name: ``"ocean"``, ``"night"``, ``"pweza"`` or ``"journal"``.

    Returns:
        The style.

    Raises:
        UnknownChoiceError: If ``name`` is not a preset.

    Examples:
        >>> preset("ocean").palette.subject
        '#0369A1'
    """
    if name not in PRESETS:
        raise UnknownChoiceError("style", name, tuple(PRESETS))
    return PRESETS[name]
