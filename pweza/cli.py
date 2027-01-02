"""The ``pweza`` command: list the presets, write a specimen of each, and check the figures of a folder."""

import argparse
from collections.abc import Sequence
from pathlib import Path
import sys
from typing import Any

import numpy as np

import pweza as pw
from pweza import lint
from pweza.style import PRESETS

BACKENDS = ("letsplot", "plotnine", "matplotlib")


def specimen_frame() -> Any:
    """A simulated load of three days, to show a preset on a chart.

    Returns:
        One row for each hour of each day, with ``hour``, ``load`` and ``day``.

    Examples:
        >>> specimen_frame().shape
        (72, 3)
    """
    import pandas as pd

    hours = np.arange(24)
    shape = 0.6 + 0.3 * np.sin((hours - 6) / 24 * 2 * np.pi) + 0.2 * np.exp(-(((hours - 19) / 2.5) ** 2))
    days = {"Monday": 1.0, "Tuesday": 0.92, "Sunday": 0.78}
    return pd.DataFrame(
        [
            (hour, float(level * value), day)
            for day, level in days.items()
            for hour, value in zip(hours, shape, strict=True)
        ],
        columns=["hour", "load", "day"],
    )


def write_specimens(folder: Path, styles: Sequence[str], backend: str) -> list[Path]:
    """Write one specimen line chart for each preset, so that the presets can be compared side by side.

    Args:
        folder: Where to write, created when missing.
        styles: The preset names.
        backend: The engine.

    Returns:
        The files written.

    Raises:
        UnknownChoiceError: If a preset name is not known.
    """
    folder.mkdir(parents=True, exist_ok=True)
    frame = specimen_frame()
    written: list[Path] = []
    for name in styles:
        figure = pw.line(
            frame,
            "hour",
            "load",
            by="day",
            subject="Monday",
            title=f"The {name} preset",
            subtitle="Three simulated days",
            source="Simulated data",
            xlabel="Hour of the day",
            ylabel="Load, kW",
            xticks="hours",
            label_ends=True,
            style=name,
            backend=backend,
        )
        path = folder / f"{name}.svg"
        pw.save(figure, path, alt=f"A line chart of three simulated days in the {name} preset, Monday drawn heavy")
        written.append(path)
    return written


def build_parser() -> argparse.ArgumentParser:
    """The argument parser of the command.

    Returns:
        The parser, with the subcommands ``presets``, ``gallery`` and ``check``.

    Examples:
        >>> build_parser().parse_args(["presets"]).command
        'presets'
    """
    parser = argparse.ArgumentParser(prog="pweza", description="Figures, tables and diagrams in one brand.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("presets", help="list the style presets")
    gallery = commands.add_parser("gallery", help="write one specimen chart for each preset")
    gallery.add_argument("folder", help="the folder to write the SVG files into")
    gallery.add_argument(
        "--style", action="append", choices=sorted(PRESETS), help="a preset; every preset when omitted"
    )
    gallery.add_argument("--backend", choices=BACKENDS, default="letsplot")
    check = commands.add_parser("check", help="check the SVG files of folders for alternative text")
    check.add_argument("folders", nargs="+", help="the folders to search")
    return parser


def main(arguments: Sequence[str] | None = None) -> int:
    """Run the command.

    Args:
        arguments: The command line without the program name; ``sys.argv`` when omitted.

    Returns:
        The exit status: 0 on success, 1 when a check finds a problem.

    Examples:
        >>> import contextlib, io
        >>> with contextlib.redirect_stdout(io.StringIO()):
        ...     status = main(["presets"])
        >>> status
        0
    """
    options = build_parser().parse_args(sys.argv[1:] if arguments is None else list(arguments))
    if options.command == "presets":
        for name, style in PRESETS.items():
            sys.stdout.write(f"{name}\t{style.palette.subject}\t{style.palette.background}\n")
        return 0
    if options.command == "gallery":
        for path in write_specimens(Path(options.folder), options.style or list(PRESETS), options.backend):
            sys.stdout.write(f"{path}\n")
        return 0
    return lint.main(options.folders)


if __name__ == "__main__":
    raise SystemExit(main())
