"""Figure lint: the rules of the figure standard, checked on a style, a figure or a folder of SVG files.

The rules are those the documentation states: text of at least 7 pt at the printed size, text contrast of at least
4.5:1 and mark contrast of at least 3:1 on the background, and a text alternative in every SVG file. ``save`` runs the
style and figure checks and warns about what it finds; ``python -m pweza.lint folder ...`` checks the alternative
text of every SVG file in the folders and exits with 1 when one is missing.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
import re
import sys
from typing import Any

from pweza.colour import contrast_ratio
from pweza.settings import resolve
from pweza.style import Style

MINIMUM_TEXT_POINTS = 7.0
MINIMUM_TEXT_CONTRAST = 4.5
MINIMUM_MARK_CONTRAST = 3.0


@dataclass(frozen=True, slots=True)
class Finding:
    """One rule that a style, figure or file breaks.

    Attributes:
        rule: A short name of the rule, such as ``"text-size"``.
        message: What is wrong and what to do.
    """

    rule: str
    message: str


def check_style(style: Style | str | None = None) -> list[Finding]:
    """Check a style against the text size and contrast rules.

    Args:
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        One finding for each broken rule; empty for a style that passes.
    """
    chosen = resolve(style)[0]
    palette = chosen.palette
    findings = [
        Finding("text-size", f"{name} is {value:g} pt, below the {MINIMUM_TEXT_POINTS:g} pt minimum")
        for name, value in (("label_size", chosen.label_size), ("note_size", chosen.note_size))
        if value < MINIMUM_TEXT_POINTS
    ]
    findings += [
        Finding(
            "text-contrast", f"{name} {colour} has {ratio:.1f}:1 on the background, below {MINIMUM_TEXT_CONTRAST:g}:1"
        )
        for name, colour in (("ink", palette.ink), ("grey_dark", palette.grey_dark))
        if (ratio := contrast_ratio(colour, palette.background)) < MINIMUM_TEXT_CONTRAST
    ]
    findings += [
        Finding(
            "mark-contrast", f"{name} {colour} has {ratio:.1f}:1 on the background, below {MINIMUM_MARK_CONTRAST:g}:1"
        )
        for name, colour in (("subject", palette.subject), ("highlight", palette.highlight))
        if (ratio := contrast_ratio(colour, palette.background)) < MINIMUM_MARK_CONTRAST
    ]
    return findings


def check_figure(figure: Any) -> list[Finding]:
    """Check the text sizes of a figure as drawn.

    Only a matplotlib figure carries its final text sizes; the grammar engines take theirs from the style, which
    :func:`check_style` checks, so they return no findings here.

    Args:
        figure: What a chart returned.

    Returns:
        A finding for the smallest text when it is below the minimum; otherwise empty.
    """
    if type(figure).__module__.split(".")[0] != "matplotlib":
        return []
    from matplotlib.text import Text

    sizes = {text.get_fontsize() for text in figure.findobj(Text) if text.get_text().strip() and text.get_visible()}
    if sizes and min(sizes) < MINIMUM_TEXT_POINTS:
        return [
            Finding(
                "text-size", f"the smallest text is {min(sizes):g} pt, below the {MINIMUM_TEXT_POINTS:g} pt minimum"
            )
        ]
    return []


def check_svg(path: str | Path) -> list[Finding]:
    """Check that an SVG file has a text alternative, a title and a description.

    Args:
        path: The file.

    Returns:
        A finding when the title or the description is missing; otherwise empty.
    """
    text = Path(path).read_text(encoding="utf-8")
    missing = [tag for tag in ("title", "desc") if not re.search(rf"<{tag}[ >]", text)]
    return [Finding("alt-text", f"no <{tag}> element: pass alt= to save") for tag in missing]


def lint(figure: Any, style: Style | str | None = None) -> list[Finding]:
    """Every check that needs no file: the style and the figure.

    Args:
        figure: What a chart returned.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The findings of :func:`check_style` and :func:`check_figure`.
    """
    return [*check_style(style), *check_figure(figure)]


def check_folder(folder: str | Path) -> dict[str, list[Finding]]:
    """Check every SVG file of a folder for alternative text.

    Args:
        folder: The folder, searched recursively.

    Returns:
        File name to findings, for the files that have findings only.
    """
    root = Path(folder)
    found = {str(path.relative_to(root)): check_svg(path) for path in sorted(root.rglob("*.svg"))}
    return {name: findings for name, findings in found.items() if findings}


def main(arguments: Sequence[str] | None = None) -> int:
    """Check the SVG files of folders and print what is missing.

    Args:
        arguments: The folders to check, as on the command line without the program name; ``sys.argv`` when omitted.

    Returns:
        0 when every file passes, 1 otherwise.
    """
    given = list(sys.argv[1:] if arguments is None else arguments)
    if not given:
        sys.stderr.write("usage: python -m pweza.lint FOLDER [FOLDER ...]\n")
        return 2
    found = {f"{folder}/{name}": findings for folder in given for name, findings in check_folder(folder).items()}
    for name, findings in found.items():
        for finding in findings:
            sys.stdout.write(f"{name}: {finding.rule}: {finding.message}\n")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
