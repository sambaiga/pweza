"""Snapshots of the specifications that the charts build and of the layouts that the diagrams compute.

A snapshot is the data behind a figure, not its pixels, so it does not change with a font or an engine version. When a
change to a chart or a diagram is intended, run ``PWEZA_UPDATE_SNAPSHOTS=1 uv run pytest tests/unit/test_snapshots.py``
and review the difference in the JSON files before committing.
"""

import dataclasses

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.diagrams import Node, Station, Track, Waypoint
from pweza.diagrams.chains import chain_layout
from pweza.diagrams.checklists import checklist_layout
from pweza.diagrams.cutoffs import cutoff_layout
from pweza.diagrams.hierarchies import tree_layout
from pweza.diagrams.progressions import progression_layout
from pweza.diagrams.rollouts import rollout_layout
from pweza.diagrams.routing import routes_layout

pytestmark = pytest.mark.unit


def spec(figure) -> dict:
    return figure.as_dict()


def test_the_line_chart_with_groups_and_a_heavy_subject(day, snapshot):
    snapshot(spec(pw.line(day, "hour", "load", by="series", subject="forecast", backend="letsplot")))


def test_the_bar_chart_of_scores_by_model(scores, snapshot):
    snapshot(spec(pw.bar(scores, "model", "nrmse", by="feeder", backend="letsplot")))


def test_the_scatter_chart_with_a_limit_circle(snapshot):
    generator = np.random.default_rng(3)
    frame = pd.DataFrame({"p": generator.normal(0, 0.6, 40), "q": generator.normal(0, 0.6, 40)})
    snapshot(spec(pw.scatter(frame, "p", "q", limit=1.0, backend="letsplot")))


def test_the_contour_chart_of_a_score_over_a_grid(snapshot):
    grid = np.linspace(0, 1, 6)
    first, second = np.meshgrid(grid, grid)
    frame = pd.DataFrame(
        {"a": first.ravel(), "b": second.ravel(), "score": ((first - 0.4) ** 2 + (second - 0.6) ** 2).ravel()}
    )
    snapshot(spec(pw.contour(frame, "a", "b", "score", mark="min", backend="letsplot")))


def layout_data(layout) -> dict:
    return dataclasses.asdict(layout)


def test_the_layout_of_a_tree_with_icons_and_named_levels(snapshot):
    leaves = tuple(Node(f"House {index}", icon="house") for index in range(1, 4))
    root = Node("Substation", (Node("Transformer", leaves, icon="plug"),), icon="lightning-charge")
    snapshot(layout_data(tree_layout(root, width=6.0, levels=("Substation", "Transformer", "Customer"))))


def test_the_layout_of_a_chain_of_stations(snapshot):
    stations = [
        Station("Factory", "building-gear", "Orders of the factory", "units"),
        Station("Shop", "shop", "Sales", "units"),
    ]
    snapshot(layout_data(chain_layout(stations, width=5.0, lead="lead time", title="Chain")))


def test_the_layout_of_a_hub_with_sources_and_targets(snapshot):
    snapshot(layout_data(routes_layout(["Lags", "Distance"], "Shared model", ["Forecast"], width=6.0, title="Hub")))


def test_the_layout_of_a_checklist(snapshot):
    snapshot(layout_data(checklist_layout(["Storage", "No action"], [True, False], width=3.0, title="Options")))


def test_the_layout_of_a_cutoff(snapshot):
    lanes = [Track("History", "load", "graph-up"), Track("Calendar", "known", "calendar3", after="known")]
    snapshot(layout_data(cutoff_layout(lanes, width=7.0, title="Inputs")))


@pytest.mark.parametrize("kind", ["direct", "recursive"])
def test_the_layout_of_a_rollout(kind, snapshot):
    snapshot(layout_data(rollout_layout(kind, steps=3, width=5.0, title=kind)))


def test_the_layout_of_a_progression(snapshot):
    terms = [Waypoint("Short term", "Weeks", "truck"), Waypoint("Long term", "Years", "building")]
    snapshot(layout_data(progression_layout(terms, width=5.0)))


def test_the_layout_of_a_chain_of_pictograms_with_a_stacked_progression(snapshot):
    from pweza.diagrams.progressions import progression_layout
    from pweza.diagrams.stacking import stack_layouts

    chain = chain_layout(
        [
            Station("Supplier", picture="crates"),
            Station("Factory", picture="factory", quantity="Orders of the factory", unit="units"),
        ],
        width=5.0,
        lead="lead time",
        goods_icon="truck",
        title="Chain",
    )
    steps = progression_layout(
        [Waypoint("Short", "Weeks", "truck"), Waypoint("Long", "Years", "building")], width=5.0, title="Horizon"
    )
    snapshot(layout_data(stack_layouts([chain, steps])))


def test_the_layout_of_a_network(snapshot):
    from pweza.diagrams.networks import Tap, network_layout

    taps = [
        Tap("House", "house", "Demand", "kW", icon="house-fill"),
        Tap("Solar", "solar-house", "Generation", "kW", tone="highlight", lift=0.3),
    ]
    source = Tap("Transformer", "transformer", "Load", "kW")
    snapshot(layout_data(network_layout(source, taps, width=5.0, title="Network")))
