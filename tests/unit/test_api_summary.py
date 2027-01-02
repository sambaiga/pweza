"""Tests that the API page lists every chart the package exports, in the table and in the entries."""

from pathlib import Path

import pytest

import pweza.charts

pytestmark = pytest.mark.integration

PAGE = Path(__file__).resolve().parents[2] / "docs" / "api" / "charts.md"


def listed(prefix: str) -> set[str]:
    """The chart names on the lines of the API page that start with ``prefix``."""
    lines = PAGE.read_text(encoding="utf-8").splitlines()
    return {line.removeprefix(prefix).split(".")[-1] for line in lines if line.startswith(prefix)}


def test_the_summary_table_lists_every_exported_chart():
    assert listed("   ~pweza.charts.") == set(pweza.charts.__all__)


def test_the_entries_document_every_exported_chart():
    assert listed(".. autofunction:: pweza.charts.") == set(pweza.charts.__all__)
