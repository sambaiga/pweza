"""The colours of a figure by role: what each colour means, not what it looks like."""

from dataclasses import dataclass

from pweza.brand.tokens import TOKENS
from pweza.colour import check_hex, diverging, sequential, tint


@dataclass(frozen=True, slots=True)
class Palette:
    """Colours of a figure, named by the role they play.

    The subject of a figure is drawn in ``subject``, the one thing to notice in ``highlight``, supporting series
    in ``support``, and context in the greys. A categorical figure draws at most four categories, in ``series``.

    Attributes:
        ink: Text, axes and the darkest marks.
        subject: The measured or forecast quantity.
        highlight: The single mark the reader should notice.
        support: A second series that stays secondary.
        band: Fill of intervals and of the area under a line.
        highlight_light: Pale tint of the highlight, for its bands.
        highlight_dark: Darker shade of the highlight, for a fourth category or a text label.
        grey: Context marks such as grid-like references and unused categories.
        grey_dark: Muted text, such as captions and source notes.
        rule: Hairlines and panel borders.
        panel: Background of a card or a facet strip.
        background: The figure background.
        danger: A violated limit; no other use.
    """

    ink: str
    subject: str
    highlight: str
    support: str
    band: str
    highlight_light: str
    highlight_dark: str
    grey: str
    grey_dark: str
    rule: str
    panel: str
    background: str
    danger: str

    def __post_init__(self) -> None:
        """Check that every role holds a ``#RRGGBB`` colour.

        Raises:
            ValueError: If a role holds anything else.
        """
        for name in self.__dataclass_fields__:
            object.__setattr__(self, name, check_hex(getattr(self, name)))

    @property
    def series(self) -> tuple[str, str, str, str]:
        """The four categorical colours, in the order they are used.

        They stay at least 10 apart in OKLab under normal vision and under each colour-vision deficiency.
        """
        return (self.subject, self.highlight, self.support, self.highlight_dark)

    def categories(self, count: int) -> tuple[str, ...]:
        """The first ``count`` categorical colours.

        Args:
            count: Number of categories, from 1 to 4.

        Returns:
            The colours.

        Raises:
            ValueError: If ``count`` is outside 1..4; group the extra categories as "other" in ``grey``.

        Examples:
            >>> len(BOOK.categories(3))
            3
        """
        if not 1 <= count <= len(self.series):
            raise ValueError(f"a figure shows between 1 and {len(self.series)} categories, got {count}; group the rest")
        return self.series[:count]

    def sequential(self, steps: int = 7) -> list[str]:
        """A light-to-dark ramp of the subject colour, for ordered values.

        Args:
            steps: Number of colours, at least 2.

        Returns:
            The colours.
        """
        return sequential(self.subject, steps)

    def diverging(self, steps: int = 7) -> list[str]:
        """A ramp from the subject colour through the background to the highlight, for values around a centre.

        Args:
            steps: Odd number of colours, at least 3.

        Returns:
            The colours.
        """
        return diverging(self.subject, self.highlight, steps, self.background)

    def role_tint(self, role: str, amount: float = 0.85) -> str:
        """A role's colour mixed towards white, for fills under marks.

        Args:
            role: The name of a role, such as ``"subject"``.
            amount: Share of white, from 0 to 1.

        Returns:
            The tinted colour.

        Raises:
            ValueError: If ``role`` is not a role of the palette.
        """
        if role not in self.__dataclass_fields__:
            raise ValueError(f"unknown role {role!r}; choose one of {', '.join(self.__dataclass_fields__)}")
        return tint(getattr(self, role), amount)


BOOK = Palette(
    ink=TOKENS["ink"],
    subject=TOKENS["blue"],
    highlight=TOKENS["orange"],
    support=TOKENS["figure-sky"],
    band=TOKENS["figure-band"],
    highlight_light=TOKENS["figure-orange-light"],
    highlight_dark=TOKENS["figure-rust"],
    grey=TOKENS["figure-grey"],
    grey_dark=TOKENS["figure-grey-dark"],
    rule=TOKENS["rule"],
    panel=TOKENS["panel"],
    background=TOKENS["white"],
    danger=TOKENS["danger"],
)

PWEZA = Palette(
    ink="#1E242B",
    subject="#0A6D8C",
    highlight="#DC7B31",
    support="#2BA4A4",
    band="#BFE0E0",
    highlight_light="#EEBC96",
    highlight_dark="#9A4F18",
    grey=TOKENS["figure-grey"],
    grey_dark=TOKENS["figure-grey-dark"],
    rule=TOKENS["rule"],
    panel=TOKENS["panel"],
    background=TOKENS["white"],
    danger=TOKENS["danger"],
)
