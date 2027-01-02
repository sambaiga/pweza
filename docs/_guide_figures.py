"""The figures that illustrate the guide pages: one small figure for each feature that a page describes."""

from pathlib import Path

from _alt import alt_for, alt_texts
from _axis_figures import axis_figures
from _backtest_figures import backtest_figures, slide_figures
from _calibration_figures import calibration_figures as onset_calibration_figures
from _categorical_figures import categorical_figures
from _diagram_figures import concept_diagrams, screening_diagrams, workflow_diagrams
from _forecast_figures import forecast_figures
from _gallery import feeder_day, skill_change, skill_matrix
from _planning_figures import drawing_diagrams, planning_diagrams
from _simulated_figures import simulated_figures
from _story_figures import story_figures
from _table_examples import table_examples
from _toolkit_figures import toolkit_figures
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd

import pweza as pw
from pweza.colour import contrast_ratio, simulate
from pweza.style import DEFAULT_ASPECTS

DEFICIENCIES = ("protanopia", "deuteranopia", "tritanopia")


def three_series() -> pd.DataFrame:
    """Forecast, persistence and observed load of one synthetic feeder day.

    Returns:
        One row per hour and series.
    """
    day = feeder_day()
    forecast = day[day["series"] == "forecast"]
    persistence = forecast.assign(
        series="persistence", load=forecast["load"].shift(3).bfill() + 1.5, lower=None, upper=None
    )
    return pd.concat([day, persistence], ignore_index=True)


def coverage_by_hour() -> pd.DataFrame:
    """Empirical coverage of a 90 % interval by hour for two models.

    Returns:
        One row per tile.
    """
    generator = np.random.default_rng(3)
    hours = [f"{hour:02d}" for hour in range(0, 24, 4)]
    rows = [
        (model, hour, float(np.clip(generator.normal(centre, 0.04), 0.7, 1.0)))
        for model, centre in (("linear", 0.84), ("neural", 0.90))
        for hour in hours
    ]
    return pd.DataFrame(rows, columns=["model", "hour", "coverage"])


def line_figures() -> dict[str, object]:
    """Figures for the line chart options.

    Returns:
        Figure name to figure.
    """
    day = three_series()
    args = ("hour", "load")
    common = {"by": "series", "ylabel": "Net load (kW)", "xlabel": "Hour", "size": "half"}
    hours = np.arange(24)
    load = 52 + 18 * np.sin((hours - 6) / 24 * 2 * np.pi)
    quickstart = pd.DataFrame({"hour": hours, "load": load, "lower": load - 7, "upper": load + 7})
    quiet = pd.DataFrame({"hour": hours, "load": 30 + 6 * np.sin(hours / 24 * 2 * np.pi)})
    busy = pd.DataFrame({"hour": hours, "load": 55 + 18 * np.sin((hours - 6) / 24 * 2 * np.pi)})
    limits = pw.shared_limits(quiet["load"], busy["load"])
    return {
        "line-options": pw.line(
            day,
            "hour",
            "load",
            by="series",
            subject="forecast",
            points=["observed"],
            dashed=["persistence"],
            reference=55.0,
            lower="lower",
            upper="upper",
            ylabel="Net load (kW)",
            xlabel="Hour",
            size="half",
        ),
        "chart-subtitle": pw.line(
            quickstart,
            "hour",
            "load",
            title="The evening peak moves later",
            subtitle="Hourly load of one feeder, kW",
            source="Simulated feeder",
            size="half",
        ),
        "chart-shared-quiet": pw.line(quiet, "hour", "load", limits=limits, title="Quiet day", size="third"),
        "chart-shared-busy": pw.line(busy, "hour", "load", limits=limits, title="Busy day", size="third"),
        "concept-contract": pw.line(day, *args, by="series", size="half"),
        "quickstart-forecast": pw.line(
            quickstart, "hour", "load", lower="lower", upper="upper", title="Forecast and 90 % interval"
        ),
        "line-subject": pw.line(day, *args, subject="forecast", title="One subject line", **common),
        "line-dashed-points": pw.line(
            day,
            *args,
            subject="forecast",
            dashed=["persistence"],
            points=["observed"],
            title="Dashed and marked",
            **common,
        ),
        "line-interval": pw.line(
            day[day["series"] != "persistence"],
            *args,
            by="series",
            subject="forecast",
            lower="lower",
            upper="upper",
            title="Interval around the subject",
            ylabel="Net load (kW)",
            xlabel="Hour",
            size="half",
        ),
        "line-reference": pw.line(
            day[day["series"] != "persistence"],
            *args,
            by="series",
            subject="forecast",
            reference=80.0,
            title="A reference level",
            ylabel="Net load (kW)",
            xlabel="Hour",
            size="half",
        ),
    }


def size_figures() -> dict[str, object]:
    """One chart at the sizes and aspects the guide describes.

    Returns:
        Figure name to figure.
    """
    day = feeder_day()
    day = day[day["series"] == "forecast"]
    base = {"ylabel": "Net load (kW)", "xlabel": "Hour", "backend": "matplotlib"}
    return {
        "size-half": pw.line(day, "hour", "load", size="half", title="Half of the text width", **base),
        "size-phone": pw.line(day, "hour", "load", size="phone", title="Phone width", **base),
        "aspect-tall": pw.line(day, "hour", "load", size="half", aspect=1.2, title="Aspect 1.2, taller", **base),
        "aspect-wide": pw.line(
            day, "hour", "load", size="half", aspect=DEFAULT_ASPECTS["line"] * 1.5, title="Aspect 3, wider", **base
        ),
    }


def group_transitions() -> pd.DataFrame:
    """The share of the members of each group at the start that sit in each group at the end, on simulated data.

    Returns:
        One row for each pair of groups, with the columns ``end``, ``start`` and ``share``; most shares are zero.
    """
    shares = np.array(
        [
            [0.62, 0.00, 0.00, 0.30, 0.08],
            [0.00, 0.78, 0.04, 0.00, 0.18],
            [0.00, 0.00, 0.91, 0.09, 0.00],
            [0.05, 0.00, 0.00, 0.95, 0.00],
            [0.00, 0.20, 0.00, 0.00, 0.80],
        ]
    )
    names = [str(number) for number in range(1, 6)]
    return pd.DataFrame(
        [(end, start, shares[row, column]) for row, start in enumerate(names) for column, end in enumerate(names)],
        columns=["end", "start", "share"],
    )


def agreement_scores() -> pd.DataFrame:
    """The agreement of the groups found in three settings at three sites, on simulated data.

    Returns:
        One row for each site, with the agreement between consecutive periods, between two resamples of one period
        and between two repeats of one period.
    """
    return pd.DataFrame(
        {
            "site": ["Site A", "Site B", "Site C"],
            "consecutive": [0.23, 0.18, 0.29],
            "resampled": [0.31, 0.31, 0.43],
            "repeated": [0.69, 0.73, 1.00],
        }
    )


def dumbbell_figures() -> dict[str, object]:
    """A dumbbell with three conditions on each row.

    Returns:
        Figure name to figure.
    """
    palette = pw.OCEAN
    return {
        "dumbbell-conditions": pw.dumbbell(
            agreement_scores(),
            "site",
            "consecutive",
            "resampled",
            others=["repeated"],
            colours=[palette.highlight, palette.subject, palette.ink],
            xlabel="Agreement between two sets of groups",
            size="half",
        )
    }


def heatmap_figures() -> dict[str, object]:
    """One heatmap for each colour scale, and one for a sparse matrix that starts at the background.

    Returns:
        Figure name to figure.
    """
    shared = {"xlabel": "Forecast horizon", "ylabel": "", "size": "half"}
    return {
        "scale-sequential": pw.heatmap(
            skill_matrix(), "horizon", "model", "skill", title="Sequential: a magnitude", **shared
        ),
        "scale-diverging": pw.heatmap(
            skill_change(),
            "horizon",
            "model",
            "change",
            scale="diverging",
            title="Diverging: a signed change",
            **shared,
        ),
        "scale-coverage": pw.heatmap(
            coverage_by_hour(),
            "hour",
            "model",
            "coverage",
            scale="coverage",
            centre=0.9,
            title="Coverage against the nominal 0.90",
            xlabel="Hour",
            ylabel="",
            size="half",
        ),
        "scale-worst-best": pw.heatmap(
            skill_matrix(), "horizon", "model", "skill", scale="worst_best", title="Worst to best: a score", **shared
        ),
        "scale-blank-start": pw.heatmap(
            group_transitions(),
            "end",
            "start",
            "share",
            from_background=True,
            title="Sequential from the background: a sparse matrix",
            xlabel="Group at the end",
            ylabel="Group at the start",
            size="half",
        ),
    }


def swatch_figure(rows: dict[str, list[str]], title: str, size: str = "column"):
    """Rows of colour swatches, one row for each named list of colours.

    Args:
        rows: Row label to its colours.
        title: The figure title.
        size: Size name of the figure.

    Returns:
        A matplotlib figure.
    """
    from pweza.engines import pyplot
    from pweza.settings import current_style
    from pweza.sizes import figure_size

    style = current_style()
    width = figure_size(size)[0]
    height = 0.42 * len(rows) + 0.55
    columns = 7  # every row has the same cell width, so a short row does not stretch its swatches
    with pyplot.styled_figure(style, width, height) as (figure, axes):
        for row, (label, colours) in enumerate(rows.items()):
            for column, colour in enumerate(colours):
                axes.add_patch(
                    Rectangle(
                        (column, -row),
                        0.94,
                        0.82,
                        facecolor=colour,
                        edgecolor=style.palette.grey,
                        linewidth=style.context_width,
                    )
                )
                ink = max(
                    (style.palette.ink, style.palette.background), key=lambda shade: contrast_ratio(shade, colour)
                )
                axes.text(
                    column + 0.47,
                    -row + 0.41,
                    colour.upper(),
                    ha="center",
                    va="center",
                    fontsize=style.note_size,
                    color=ink,
                )
            axes.text(
                -0.2, -row + 0.41, label, ha="right", va="center", fontsize=style.label_size, color=style.palette.ink
            )
        axes.set_xlim(-0.2, columns)
        axes.set_ylim(-len(rows) + 0.7, 1.0)
        axes.axis("off")
        figure.subplots_adjust(left=0.2, right=0.99, top=0.84, bottom=0.03)
        figure.text(
            0.01,
            0.94,
            title,
            ha="left",
            va="top",
            fontsize=style.title_size,
            color=style.palette.ink,
            fontweight="semibold",
        )
    return figure


def pit_values() -> pd.DataFrame:
    """Probability integral transform values of three synthetic forecasts of the same series.

    Returns:
        One row per value, with the forecast it belongs to.
    """
    generator = np.random.default_rng(11)
    sizes = 400
    return pd.DataFrame(
        {
            "pit": np.concatenate(
                [generator.random(sizes), generator.beta(4, 4, sizes), generator.beta(0.6, 0.6, sizes)]
            ),
            "forecast": ["calibrated"] * sizes + ["too wide"] * sizes + ["too narrow"] * sizes,
        }
    )


def calibration_figures() -> dict[str, object]:
    """Coverage by hour and the PIT ECDF difference.

    Returns:
        Figure name to figure.
    """
    hours = list(range(0, 24, 2))
    generator = np.random.default_rng(4)
    counts = [int(generator.integers(60, 400)) for _ in hours]
    coverage = pd.DataFrame(
        {
            "hour": hours * 2,
            "coverage": [
                float(np.clip(generator.normal(centre, 0.02), 0.6, 1.0)) for centre in (0.9, 0.82) for _ in hours
            ],
            "count": counts * 2,
            "model": ["neural"] * len(hours) + ["linear"] * len(hours),
        }
    )
    return {
        "coverage-by-hour": pw.coverage(
            coverage,
            "hour",
            "coverage",
            "count",
            0.9,
            by="model",
            title="Coverage by hour",
            xlabel="Hour",
            size="half",
        ),
        "pit-ecdf": pw.pit_ecdf(pit_values(), "pit", by="forecast", title="PIT ECDF difference", size="half"),
    }


def change_figures() -> dict[str, object]:
    """The change chart for a proposed method against a reference.

    Returns:
        Figure name to figure.
    """
    models = pd.DataFrame(
        {
            "model": ["Persistence", "Linear", "Forest", "Neural", "Transformer", "Proposed"],
            "change": [0.0, -0.12, -0.2, -0.27, 0.04, -0.38],
        }
    )
    return {
        "change-bars": pw.change_bars(
            models, "model", "change", subject="Proposed", reference="persistence", title="Change in MAE", size="half"
        )
    }


def palette_figures() -> dict[str, object]:
    """Swatch figures of the palette, its ramps and what it looks like under colour-vision deficiency.

    Returns:
        Figure name to figure.
    """
    palette = pw.preset("ocean").palette
    categories = list(palette.series)
    return {
        "palette-roles": swatch_figure(
            {
                "Subject": [palette.subject],
                "Highlight": [palette.highlight],
                "Ink": [palette.ink],
                "Support": [palette.support],
                "Grey": [palette.grey, palette.grey_dark],
            },
            "Roles of the ocean preset",
        ),
        "palette-ramps": swatch_figure(
            {
                "Sequential": pw.colour.sequential(palette.subject, 7),
                "Diverging": pw.colour.diverging(palette.subject, palette.highlight, 7),
            },
            "Ramps in OKLab",
        ),
        "palette-vision": swatch_figure(
            {
                "Normal": categories,
                **{name.capitalize(): [simulate(colour, name) for colour in categories] for name in DEFICIENCIES},
            },
            "The four categories under colour-vision deficiency",
        ),
    }


def preset_figures() -> dict[str, object]:
    """The same line chart in each preset.

    Returns:
        Figure name to figure.
    """
    day = three_series()
    day = day[day["series"] != "persistence"]
    return {
        f"preset-{name}": pw.line(
            day,
            "hour",
            "load",
            by="series",
            subject="forecast",
            style=name,
            title=f"The {name} preset",
            ylabel="Net load (kW)",
            xlabel="Hour",
            size="half",
            backend="matplotlib",
        )
        for name in ("ocean", "night", "pweza", "journal", "lagoon", "web")
    }


def table_html() -> dict[str, str]:
    """The HTML of the tables shown in the guide.

    Returns:
        File name to HTML.
    """
    runs = pd.DataFrame(
        {
            "model": ["persistence", "linear", "neural"],
            "mae": [4.21, 3.10, 2.64],
            "crps": [3.02, 2.35, 1.98],
            "skill": [0.0, 0.26, 0.37],
        }
    )
    return {
        "table.html": pw.table(
            runs, title="Skill by model", stub="model", notes={"mae": "mean absolute error"}
        ).as_raw_html(),
        "metrics.html": pw.metrics(
            runs, lower_is_better=["mae", "crps"], higher_is_better=["skill"], stub="model", title="Best value marked"
        ).as_raw_html(),
    }


def write_guide_figures(target: Path) -> None:
    """Write every guide figure as an SVG and every table as an HTML file.

    Args:
        target: The folder to write into, created when missing.
    """
    target.mkdir(parents=True, exist_ok=True)
    groups = (
        line_figures,
        size_figures,
        heatmap_figures,
        dumbbell_figures,
        calibration_figures,
        change_figures,
        forecast_figures,
        story_figures,
        backtest_figures,
        simulated_figures,
        onset_calibration_figures,
        slide_figures,
        workflow_diagrams,
        screening_diagrams,
        concept_diagrams,
        planning_diagrams,
        drawing_diagrams,
        categorical_figures,
        axis_figures,
        toolkit_figures,
        palette_figures,
        preset_figures,
    )
    alts = alt_texts(Path(__file__).parent)
    for group in groups:
        for name, figure in group().items():
            pw.save(figure, target / f"{name}.svg", alt=alt_for(name, alts))
    for name, html in (table_html() | table_examples()).items():
        (target / name).write_text(html, encoding="utf-8")
