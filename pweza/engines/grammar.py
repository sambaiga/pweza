"""The grammar-of-graphics engines, lets-plot and plotnine, behind one adapter.

The two libraries share the names of their layers, scales and themes, so a chart is written once against
``Grammar``. What differs is confined to this module: how a figure is sized, the unit of font sizes, how
text is made bold and aligned, and how an axis title is hidden.
"""

from dataclasses import dataclass
import importlib
from types import ModuleType
from typing import Any

from pweza.axes import AxisLimits
from pweza.errors import EngineNotInstalledError, UnknownChoiceError
from pweza.settings import current_halo
from pweza.style import Style
from pweza.typefaces import EMPHASIS_WEIGHT, register_typefaces

LIBRARIES = {"letsplot": "lets_plot", "plotnine": "plotnine"}
#: lets-plot sizes text in pixels at 100 pixels per inch; plotnine uses points.
LETSPLOT_POINTS_TO_PIXELS = 100 / 72
LETSPLOT_PIXELS_PER_INCH = 100
#: lets-plot draws the text of a text layer somewhat larger, and its points smaller, than
#: plotnine at the same numeric size; these factors make the two agree.
LETSPLOT_TEXT_LAYER_SCALE = 0.75
LETSPLOT_POINT_SCALE = 1.25
#: A small marker of a numeric size is drawn about this many times smaller by lets-plot than by plotnine.
LETSPLOT_SMALL_MARKER_SCALE = 0.45
PLOTNINE_SMALL_MARKER_SCALE = 0.5
#: A line of one numeric size looks as heavy as a matplotlib line this many times wider, in points.
GRAMMAR_LINE_RATIO = 1.5
LETSPLOT_HALO_OPACITY = 0.85  # the background box behind a direct label, so the line shows faintly through
LETSPLOT_HALO_PADDING = 0.1
LETSPLOT_HALO_WIDTH = 3.0  # pixels of the native outline round a direct label
PLOTNINE_HALO_WIDTH = 2.0  # points of background outline around a direct label


@dataclass(frozen=True, slots=True)
class Titles:
    """The texts of a figure: a title and the two axis titles, where an empty axis title is hidden.

    Attributes:
        title: The figure title, or ``None`` for none.
        horizontal: The horizontal axis title; ``""`` hides it.
        vertical: The vertical axis title; ``""`` hides it.
        subtitle: A line under the figure title, or ``None`` for none.
        source: The origin of the data, written under the plot, or ``None`` for none.
    """

    title: str | None
    horizontal: str
    vertical: str
    subtitle: str | None = None
    source: str | None = None


class Grammar:
    """One grammar-of-graphics engine: layers by delegation, and the few things that differ by method."""

    def __init__(self, backend: str) -> None:
        """Import the engine's library.

        Args:
            backend: ``"letsplot"`` or ``"plotnine"``.

        Raises:
            UnknownChoiceError: If ``backend`` is not a grammar engine.
            EngineNotInstalledError: If the library is not installed.
        """
        if backend not in LIBRARIES:
            raise UnknownChoiceError("grammar engine", backend, tuple(LIBRARIES))
        self.backend = backend
        self.module: ModuleType = self.import_library(backend)
        if backend == "plotnine":
            register_typefaces()  # plotnine draws with matplotlib, which must know the bundled fonts

    @staticmethod
    def import_library(backend: str) -> ModuleType:
        """Import the library of an engine, or explain how to install it.

        Args:
            backend: ``"letsplot"`` or ``"plotnine"``.

        Returns:
            The imported module.

        Raises:
            EngineNotInstalledError: If the library is not installed.
        """
        try:
            return importlib.import_module(LIBRARIES[backend])
        except ImportError as error:
            raise EngineNotInstalledError(backend, backend) from error

    def __getattr__(self, name: str) -> Any:
        """Give the library's layer, scale and theme functions, so ``grammar.geom_line`` works for both engines.

        Args:
            name: The name in the library.

        Returns:
            The library's object of that name.
        """
        return getattr(self.module, name)

    @property
    def pixels(self) -> bool:
        """Whether this engine sizes figures and text in pixels (lets-plot) instead of inches and points."""
        return self.backend == "letsplot"

    def end_label(
        self, mapping: Any, data: Any, colour: str, points: float, font: str, background: str, align: str = "left"
    ) -> Any:
        """A text layer for direct labels, left-aligned and kept legible over lines by a halo of the background.

        lets-plot draws its halo option in SVG but fails to export it to PNG, so by default the halo is a borderless,
        nearly opaque label box in the background colour; ``pweza.use(halo="native")`` draws the outline instead, for
        SVG files and notebooks. plotnine outlines the text with a matplotlib path effect.

        Args:
            mapping: The aesthetics, with ``x``, ``y`` and ``label``.
            data: One row per label.
            colour: Text colour.
            points: Text size in points.
            font: Font family.
            background: The colour of the halo.
            align: ``"left"`` to start the text at its position, ``"centre"`` to centre it, ``"right"`` to end it there.

        Returns:
            A layer to add to a plot.
        """
        if self.pixels and current_halo() == "native":
            return self.geom_text(
                mapping,
                data=data,
                color=colour,
                size=self.text_size(points),
                family=font,
                hjust={"left": 0, "centre": 0.5, "right": 1}[align],
                halo_width=LETSPLOT_HALO_WIDTH,
                halo_color=background,
            )
        if self.pixels:
            return self.geom_label(
                mapping,
                data=data,
                color=colour,
                fill=background,
                alpha=LETSPLOT_HALO_OPACITY,
                label_size=0,
                label_padding=LETSPLOT_HALO_PADDING,
                label_r=0,
                size=self.text_size(points),
                family=font,
                hjust={"left": 0, "centre": 0.5, "right": 1}[align],
            )
        from matplotlib.patheffects import withStroke

        return self.geom_text(
            mapping,
            data=data,
            color=colour,
            size=self.text_size(points),
            family=font,
            ha={"left": "left", "centre": "center", "right": "right"}[align],
            path_effects=[withStroke(linewidth=PLOTNINE_HALO_WIDTH, foreground=background)],
        )

    def value_label(self, mapping: Any, data: Any, colour: str, points: float, font: str, *, align: str) -> Any:
        """A text layer that prints a value beside a mark, left or right aligned.

        Args:
            mapping: The aesthetics, with ``x``, ``y`` and ``label``.
            data: One row per label.
            colour: Text colour.
            points: Text size in points.
            font: Font family.
            align: ``"left"`` to start the text at its position, ``"right"`` to end it there, ``"centre"`` to centre it.

        Returns:
            A layer to add to a plot.
        """
        if self.pixels:
            return self.geom_text(
                mapping,
                data=data,
                color=colour,
                size=self.text_size(points),
                family=font,
                hjust={"left": 0, "right": 1, "centre": 0.5}[align],
            )
        horizontal = {"left": "left", "right": "right", "centre": "center"}[align]
        return self.geom_text(mapping, data=data, color=colour, size=points, family=font, ha=horizontal)

    def theme(self, style: Style, hidden: tuple[str, ...] = (), *, legend: bool = True) -> Any:
        """The family theme in the spelling of this engine.

        Args:
            style: The style to draw.
            hidden: Which axis titles to hide, from ``"x"`` and ``"y"``.
            legend: Whether to show the legend, below the plot.

        Returns:
            A theme to add to a plot.
        """
        palette = style.palette
        unit = LETSPLOT_POINTS_TO_PIXELS if self.pixels else 1.0
        blank = self.element_blank()
        bold = {"face": "bold", "hjust": 0} if self.pixels else {"weight": EMPHASIS_WEIGHT, "ha": "left"}
        left = {"hjust": 0} if self.pixels else {"ha": "left"}
        major_y = self.element_line(color=palette.rule, size=0.5) if style.grid else blank
        return self.theme_minimal() + self.module.theme(
            panel_grid_minor=blank,
            panel_grid_major_x=blank,
            panel_grid_major_y=major_y,
            axis_text=self.element_text(color=palette.grey_dark, size=style.label_size * unit, family=style.font),
            axis_title=self.element_text(color=palette.ink, size=style.label_size * unit, family=style.font),
            axis_line=self.element_line(color=palette.grey, size=0.5),
            legend_position="bottom" if legend else "none",
            legend_title=blank,
            legend_background=self.element_rect(fill=palette.background, color=palette.background),
            legend_text=self.element_text(color=palette.ink, size=style.note_size * unit, family=style.font),
            plot_title=self.element_text(
                color=palette.ink, size=style.title_size * unit, family=style.heading_font, **bold
            ),
            plot_subtitle=self.element_text(
                color=palette.grey_dark, size=style.label_size * unit, family=style.font, **left
            ),
            plot_caption=self.element_text(
                color=palette.grey_dark, size=style.note_size * unit, family=style.font, **left
            ),
            plot_background=self.element_rect(fill=palette.background, color=palette.background),
            **{f"axis_title_{name}": blank for name in hidden},
        )

    def text_size(self, points: float) -> float:
        """The size argument of a text layer that draws ``points`` point text on this engine.

        Args:
            points: Text size in points.

        Returns:
            The value to pass as ``size`` to ``geom_text``.

        Examples:
            >>> Grammar("plotnine").text_size(9)
            9
        """
        return points * LETSPLOT_TEXT_LAYER_SCALE if self.pixels else points

    def marker_size(self, points: float) -> float:
        """The size argument of a small marker layer that draws the same dot on both engines.

        Args:
            points: Marker diameter in points as plotnine reads it.

        Returns:
            The value to pass as ``size`` to ``geom_point``.

        Examples:
            >>> Grammar("plotnine").marker_size(2.0)
            1.0
        """
        return points * LETSPLOT_SMALL_MARKER_SCALE if self.pixels else points * PLOTNINE_SMALL_MARKER_SCALE

    @property
    def no_line(self) -> str:
        """The line type of a series that is drawn as markers only.

        plotnine draws nothing for ``"None"``, so the legend key shows the marker alone. lets-plot drops the whole key
        for a blank line type, so there the key keeps a short line stub beside the marker.
        """
        return "solid" if self.pixels else "None"

    @property
    def no_shape(self) -> int | str:
        """The ``shape`` that draws nothing, for a legend key that should show no marker."""
        return ""

    @property
    def hollow_circle(self) -> int | str:
        """The ``shape`` argument of a point layer for a circle with an outline and its own fill.

        Returns:
            21 for lets-plot, ``"o"`` for plotnine.

        Examples:
            >>> Grammar("plotnine").hollow_circle
            'o'
        """
        return 21 if self.pixels else "o"

    @staticmethod
    def line_size(points: float) -> float:
        """The size argument of a line layer that draws a line of ``points`` points, as matplotlib draws it.

        Args:
            points: Line width in points.

        Returns:
            The value to pass as ``size`` to a line layer.

        Examples:
            >>> Grammar.line_size(1.5)
            1.0
        """
        return points / GRAMMAR_LINE_RATIO

    def value_axis(self, limits: AxisLimits, *, log: bool = False) -> Any:
        """A scale that fixes the vertical axis to limits and round ticks.

        Args:
            limits: Where the axis starts and ends and where its ticks are.
            log: Whether the axis is logarithmic.

        Returns:
            A scale to add to a plot.
        """
        scale = self.scale_y_log10 if log else self.scale_y_continuous
        shown = {"labels": list(limits.labels)} if limits.labels else {}
        return scale(limits=(limits.bottom, limits.top), breaks=list(limits.ticks), **shown)

    def point_size(self, size: float) -> float:
        """The size argument of a point layer that draws the same dot on both engines.

        Args:
            size: Point size as plotnine reads it.

        Returns:
            The value to pass as ``size`` to ``geom_point``.

        Examples:
            >>> Grammar("plotnine").point_size(4)
            4
        """
        return size * LETSPLOT_POINT_SCALE if self.pixels else size

    def size(self, width: float, height: float) -> Any:
        """A layer that sets the figure size.

        Args:
            width: Width in inches.
            height: Height in inches.

        Returns:
            Something to add to a plot.
        """
        if self.pixels:
            return self.ggsize(int(width * LETSPLOT_PIXELS_PER_INCH), int(height * LETSPLOT_PIXELS_PER_INCH))
        return self.module.theme(figure_size=(width, height))

    def finish(
        self,
        plot: Any,
        style: Style,
        titles: Titles,
        width: float,
        height: float,
        *,
        legend: bool = True,
        crowded: bool = False,
    ) -> Any:
        """Add the titles, the theme and the size to a plot of layers.

        Args:
            plot: The plot with its layers and scales.
            style: The style to draw.
            titles: The figure and axis titles.
            width: Figure width in inches.
            height: Figure height in inches.
            legend: Whether to show the legend.
            crowded: Whether the names on the horizontal axis are too wide for their slots; plotnine then turns them
                upright (lets-plot turns crowded names by itself).

        Returns:
            The finished plot, an object of the engine's own library.
        """
        shown = {
            name: text
            for name, text in (
                ("title", titles.title),
                ("subtitle", titles.subtitle),
                ("caption", f"Source: {titles.source}" if titles.source else None),
                ("x", titles.horizontal),
                ("y", titles.vertical),
            )
            if text
        }
        hidden = tuple(name for name, text in (("x", titles.horizontal), ("y", titles.vertical)) if not text)
        turned = self.module.theme(axis_text_x=self.element_text(angle=90)) if crowded and not self.pixels else None
        finished = plot + self.labs(**shown) + self.theme(style, hidden, legend=legend) + self.size(width, height)
        return finished + turned if turned is not None else finished
