"""Tests of the timeline and gauge diagrams."""

import matplotlib.figure
import pytest

from pweza.diagrams.measures import gauge, timeline
from pweza.diagrams.schedules import Bar, Milestone

pytestmark = pytest.mark.unit


def test_a_timeline_returns_a_figure():
    figure = timeline([Bar("Data", 0, 3), Bar("Model", 2, 8)], [Milestone(3.5, "Calibrated")])
    assert isinstance(figure, matplotlib.figure.Figure)


def test_a_gauge_returns_a_figure():
    assert isinstance(gauge(1.06, limit=1.10, span=(1.0, 1.14), label="1.06 per unit"), matplotlib.figure.Figure)


def test_a_gauge_with_a_reading_outside_its_span_still_draws():
    assert isinstance(gauge(2.0, limit=1.10, span=(1.0, 1.14)), matplotlib.figure.Figure)
