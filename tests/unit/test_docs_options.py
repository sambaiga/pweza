"""Tests that the options table of the guide lists the charts whose signatures have each option."""

import inspect
from pathlib import Path
import re

import pytest

import pweza as pw

pytestmark = pytest.mark.unit
PAGE = Path(__file__).resolve().parents[2] / "docs" / "guide" / "options.md"
ROW = re.compile(r"^\| (?P<options>`[^|]+?) \| (?P<charts>`pw\.[^|]+?) \|", re.MULTILINE)


def documented() -> dict[str, set[str]]:
    """The charts that the page lists for each option.

    Returns:
        Option name to the set of chart names.
    """
    found: dict[str, set[str]] = {}
    for row in ROW.finditer(PAGE.read_text(encoding="utf-8")):
        charts = set(re.findall(r"`pw\.(\w+)`", row["charts"]))
        for option in re.findall(r"`(\w+)`", row["options"]):
            found[option] = charts
    return found


def accepting(option: str) -> set[str]:
    """The charts whose signature has an option.

    Args:
        option: Name of the keyword.

    Returns:
        Chart names.
    """
    return {name for name in pw.charts.__all__ if option in inspect.signature(getattr(pw, name)).parameters}


@pytest.mark.parametrize("option", sorted(documented()))
def test_the_page_lists_exactly_the_charts_that_accept_each_option(option):
    assert documented()[option] == accepting(option)


def test_the_page_covers_the_options_that_several_charts_share():
    shared = {
        "reference",
        "spans",
        "notes",
        "rules",
        "xticks",
        "yticks",
        "limits",
        "decimals",
        "sort",
        "lower_is_better",
        "log",
    }
    assert shared <= set(documented())
