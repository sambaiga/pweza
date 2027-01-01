"""Tests of the drawing of the concept diagrams."""

import matplotlib.figure
import pytest

import pweza as pw
from pweza.diagrams import Node, Station, Track, Waypoint

pytestmark = pytest.mark.unit


def test_each_diagram_draws_a_figure():
    drawn = [
        pw.tree(Node("Total", (Node("a"), Node("b"))), title="Hierarchy"),
        pw.cutoff([Track("History", "load", "graph-up"), Track("Calendar", "known", "calendar3", after="known")]),
        pw.rollout("direct"),
        pw.rollout("recursive", steps=4, width=5.0),
        pw.progression([Waypoint("Short", "Weeks", "truck"), Waypoint("Long", "Years", "building")]),
        pw.chain([Station("Factory", "building-gear"), Station("Shop", "shop", "Sales", "units")], lead="lead time"),
    ]
    assert all(isinstance(figure, matplotlib.figure.Figure) for figure in drawn)


def test_a_diagram_can_be_drawn_onto_an_existing_axes():
    figure = matplotlib.figure.Figure()
    axes = figure.add_axes((0, 0, 1, 1))
    axes.set_xlim(0, 6)
    axes.set_ylim(0, 6)
    assert pw.rollout("direct", axes=axes, width=4.0) is axes


def test_the_size_name_sets_the_width():
    narrow = pw.tree(Node("Total", (Node("a"), Node("b"))), size="column")
    wide = pw.tree(Node("Total", (Node("a"), Node("b"))), size="slide")
    assert wide.get_figwidth() > narrow.get_figwidth()
