"""The figures of the LaTeX guide page, drawn with TeX and kept as files, because the documentation build has no TeX.

Run ``uv run python docs/_latex_figures.py`` on a machine with latex, dvipng and ghostscript, and commit the SVG files.
"""

from pathlib import Path

import numpy as np
import pandas as pd

import pweza as pw

SEED = 20240611
TARGET = Path(__file__).parent / "_static" / "latex"


def net_load() -> pd.DataFrame:
    """Simulated net load of a feeder over one day, in kW.

    Returns:
        One row per hour from 0 to 23, with ``hour`` and ``net_load``.
    """
    generator = np.random.default_rng(SEED)
    hour = np.arange(24)
    return pd.DataFrame(
        {"hour": hour, "net_load": 55 - 25 * np.cos((hour - 4) / 24 * 2 * np.pi) + generator.normal(0, 1.5, 24)}
    )


def model_scores() -> pd.DataFrame:
    """Simulated scores of four models whose names hold characters that LaTeX reads as commands.

    Returns:
        One row per model with ``model`` and ``crps``.
    """
    return pd.DataFrame({"model": ["qr_lgbm", "fpqr_100%", "arima_x", "naive_#1"], "crps": [1.9, 1.6, 2.4, 3.1]})


def latex_figures() -> dict[str, object]:
    """Draw the figures of the page with LaTeX on, so that the text is Computer Modern.

    Returns:
        The figures by file name.

    Raises:
        UnsupportedFeatureError: If LaTeX is asked for on an engine that cannot set it (it is not).
    """
    with pw.using(latex=True, backend="matplotlib"):
        return {
            "latex-math": pw.line(
                net_load(),
                "hour",
                "net_load",
                xticks="hours",
                title=r"Net load $P_t$ over one day",
                ylabel=r"$P_t$ (kW)",
                xlabel="Hour of day",
                size="half",
            ),
            "latex-escaped": pw.bar(
                model_scores(),
                "model",
                "crps",
                title="Percent and hash signs stay",
                ylabel="CRPS (kW)",
                xlabel="",
                size="half",
            ),
        }


def write_latex_figures(target: Path = TARGET) -> list[Path]:
    """Write the figures as SVG files.

    Args:
        target: The folder to write into, created when missing.

    Returns:
        The files written.
    """
    target.mkdir(parents=True, exist_ok=True)
    written = [pw.save(figure, target / f"{name}.svg") for name, figure in latex_figures().items()]  # ty: ignore[invalid-argument-type]
    for path in written:
        trim_trailing_space(path)
    return written


def trim_trailing_space(path: Path) -> None:
    """Remove the spaces at the end of the lines of a file, which the repository hooks would remove anyway.

    Args:
        path: The file, rewritten in place and ending in one newline.
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    write_latex_figures()
