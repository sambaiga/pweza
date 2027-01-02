"""The colours of a figure by role: what each colour means, not what it looks like."""

from collections.abc import Sequence
from dataclasses import dataclass

from pweza.brand.tokens import TOKENS
from pweza.choices import SCALE_NAMES
from pweza.colour import (
    check_hex,
    darken_to_contrast,
    diverging,
    lighten_to_contrast,
    luminance,
    sequential,
    shade,
    tint,
)
from pweza.colour.convert import hex_to_rgb, rgb_to_hex
from pweza.errors import UnknownChoiceError

DEEP_SHADE = 0.3  # share of black in the deep shade of the subject colour
LIGHT_BACKGROUND = 0.5  # relative luminance above which a background counts as light
DIVERGING_SHADE = 0.3  # share of black in the subject end of a diverging scale on a light background
COVERAGE_WASH = 0.3  # share of the background in the subject end of the coverage scale on a light background
SEQUENTIAL_START_TINT = 0.9  # share of white in the pale end of the sequential scale
SIGNIFICANT_TINT = 0.9  # share of white in the tile of a significant difference
DARK_BACKGROUND_LUMINANCE = 0.18  # a background below this relative luminance is dark
TEXT_CONTRAST = 4.5  # WCAG ratio that a label reaches on the background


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
        return (self.subject, self.highlight, self.ink, self.support)

    def categories(self, count: int) -> tuple[str, ...]:
        """The first ``count`` categorical colours.

        Args:
            count: Number of categories, from 1 to 4.

        Returns:
            The colours.

        Raises:
            ValueError: If ``count`` is outside 1..4; group the extra categories as "other" in ``grey``.

        Examples:
            >>> len(OCEAN.categories(3))
            3
        """
        if not 1 <= count <= len(self.series):
            raise ValueError(f"a figure shows between 1 and {len(self.series)} categories, got {count}; group the rest")
        return self.series[:count]

    @property
    def clusters(self) -> tuple[str, str, str, str, str, str]:
        """The six colours for groups that must be told apart: the four categorical ones, rust and a deep blue.

        The sixth needs a direct label. A figure never colours more than six unordered groups.
        """
        return (*self.series, self.highlight_dark, self.deep_subject)

    @property
    def deep_subject(self) -> str:
        """A deep shade of the subject colour, the darkest blue of a sequence and the sixth group."""
        return shade(self.subject, DEEP_SHADE)

    def colouring(self, names: Sequence[str], *, focus: str | None = None, ordered: bool = False) -> dict[str, str]:
        """Assign a colour to each name of a figure, or refuse when colour cannot carry the identity.

        Args:
            names: The groups, in drawing order.
            focus: One name drawn in the subject colour with all others in grey, for many groups.
            ordered: Whether the groups have an order, which a light-to-dark ramp of the subject colour shows.

        Returns:
            The colour of each name.

        Raises:
            ValueError: If more than six unordered groups are given without a focus, or ``focus`` is not a name.

        Examples:
            >>> OCEAN.colouring(["a", "b"])["b"] == OCEAN.highlight
            True
            >>> OCEAN.colouring(list("abcdefgh"), focus="c")["c"] == OCEAN.subject
            True
        """
        names = list(names)
        if focus is not None:
            if focus not in names:
                raise ValueError(f"focus {focus!r} is not one of the names {names}")
            return {name: self.subject if name == focus else self.grey for name in names}
        if ordered:
            ramp = self.sequential(max(len(names), 2))
            return dict(zip(names, ramp, strict=False))
        if len(names) > len(self.clusters):
            raise ValueError(
                f"colour cannot identify {len(names)} unordered groups; use a labelled axis, small multiples, "
                "a focus group with the rest grey, or an ordered ramp"
            )
        return dict(zip(names, self.clusters, strict=False))

    def readable(self, colour: str, minimum: float = TEXT_CONTRAST) -> str:
        """A colour made dark enough to be text on the background: blue and slate stay, orange and greys darken.

        Args:
            colour: The mark colour a label belongs to.
            minimum: The WCAG contrast ratio to reach on the background.

        Returns:
            The colour itself when it already reads, otherwise a darker shade of the same hue.

        Examples:
            >>> OCEAN.readable(OCEAN.subject) == OCEAN.subject
            True
            >>> OCEAN.readable(OCEAN.highlight) != OCEAN.highlight
            True
        """
        if self.dark:
            return lighten_to_contrast(colour, self.background, minimum)
        return darken_to_contrast(colour, self.background, minimum)

    @property
    def dark(self) -> bool:
        """Whether the figure background is dark, so pale tints become dark ones and text is lightened, not darkened."""
        return luminance(self.background) < DARK_BACKGROUND_LUMINANCE

    def wash(self, colour: str, amount: float = 0.85) -> str:
        """A colour mixed towards the figure background: 0 keeps it, 1 gives the background.

        On white this is a tint; on a dark surface it is the same pale wash of the colour, darkened, so a band or a
        fill recedes behind the marks in either mode.

        Args:
            colour: A hex colour.
            amount: Share of the background, from 0 to 1.

        Returns:
            The washed colour.

        Raises:
            ValueError: If ``amount`` is outside 0..1.

        Examples:
            >>> OCEAN.wash("#000000", 0.5)
            '#808080'
        """
        if not 0.0 <= amount <= 1.0:
            raise ValueError("amount must lie between zero and one")
        return rgb_to_hex(hex_to_rgb(colour) * (1 - amount) + hex_to_rgb(self.background) * amount)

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

    def scale(self, name: str) -> list[str]:
        """The anchor colours of a named colour scale, spread evenly from the lowest value to the highest.

        - ``"sequential"``: a pale tint of the subject to the subject, for a magnitude (an error, a count).
        - ``"diverging"``: subject, background, highlight, for a signed quantity around a centre. On a light
          background the subject end is a deep shade of the subject, so the two ends also differ in lightness and
          the sign survives a greyscale print.
        - ``"worst_best"``: pale highlight, background, pale subject, subject, for a score where one end is better;
          print the values, since the two ends are not told apart by lightness alone.
        - ``"coverage"``: danger, background, subject, for a coverage below, at and above its nominal level; on a
          light background the subject end is a lighter wash, so under and over coverage differ in lightness too.

        Args:
            name: One of the scale names above.

        Returns:
            The anchors, from the lowest value to the highest.

        Raises:
            UnknownChoiceError: If ``name`` is not a scale.

        Examples:
            >>> OCEAN.scale("diverging")[1] == OCEAN.background
            True
        """
        if name not in SCALE_NAMES:
            raise UnknownChoiceError("colour scale", name, SCALE_NAMES)
        light = luminance(self.background) > LIGHT_BACKGROUND
        anchors = {
            "sequential": [self.role_tint("subject", SEQUENTIAL_START_TINT), self.subject],
            "diverging": [
                shade(self.subject, DIVERGING_SHADE) if light else self.subject,
                self.background,
                self.highlight,
            ],
            "worst_best": [
                self.wash(self.highlight, 0.72),
                self.background,
                self.wash(self.subject, 0.55),
                self.subject,
            ],
            "coverage": [
                self.danger,
                self.background,
                self.wash(self.subject, COVERAGE_WASH) if light else self.subject,
            ],
        }
        return anchors[name]

    @property
    def significance(self) -> tuple[str, str]:
        """The tile colours of a significance matrix: a pale tint where the difference is significant, grey where not.

        A significant cell is nearly white so the eye passes over it; a cell that is not significant is dark, so the
        pairs that cannot be told apart stand out.
        """
        return (self.wash(self.subject, SIGNIFICANT_TINT), self.grey_dark)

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
        return self.wash(getattr(self, role), amount)


OCEAN = Palette(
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
    support="#78D0D0",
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

LAGOON_SUBJECT = "#107591"
LAGOON_HIGHLIGHT = "#DA7420"
LAGOON = Palette(
    ink="#222222",
    subject=LAGOON_SUBJECT,
    highlight=LAGOON_HIGHLIGHT,
    support="#4FD0CF",
    band=tint(LAGOON_SUBJECT, 0.78),
    highlight_light=tint(LAGOON_HIGHLIGHT, 0.6),
    highlight_dark="#9A4F12",
    grey=TOKENS["figure-grey"],
    grey_dark=TOKENS["figure-grey-dark"],
    rule=TOKENS["rule"],
    panel=TOKENS["panel"],
    background=TOKENS["white"],
    danger=TOKENS["danger"],
)

NIGHT_BACKGROUND = "#0F172A"
NIGHT_SUBJECT = "#3AA0DC"
NIGHT_HIGHLIGHT = "#E56F33"

#: The ocean colours on a dark surface: the subject and the highlight are re-stepped into the lightness band of a dark
#: surface (validated with the data-viz script: adjacent distance 28.9 in normal vision, 23.0 in protanopia, contrast
#: above 3:1), ink is pale, and bands and fills are washes towards the surface.
NIGHT = Palette(
    ink="#E2E8F0",
    subject=NIGHT_SUBJECT,
    highlight=NIGHT_HIGHLIGHT,
    support="#6FA3C4",
    band=rgb_to_hex(hex_to_rgb(NIGHT_SUBJECT) * 0.3 + hex_to_rgb(NIGHT_BACKGROUND) * 0.7),
    highlight_light=rgb_to_hex(hex_to_rgb(NIGHT_HIGHLIGHT) * 0.3 + hex_to_rgb(NIGHT_BACKGROUND) * 0.7),
    highlight_dark="#F2955F",
    grey="#475569",
    grey_dark="#94A3B8",
    rule="#334155",
    panel="#1E293B",
    background=NIGHT_BACKGROUND,
    danger="#C22727",
)
