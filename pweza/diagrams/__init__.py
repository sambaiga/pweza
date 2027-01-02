"""Block diagrams as reusable components.

``components`` and ``flow_layout``/``stack_layout`` are pure data and need no drawing library. Drawing uses
matplotlib (``pip install 'pweza[matplotlib]'``) and works on any axes whose data units are inches or millimetres, so
another library can place a diagram inside its own figure.
"""

from typing import Any

from pweza.diagrams.chains import Station, chain_layout
from pweza.diagrams.checklists import checklist_layout
from pweza.diagrams.components import Badge, Block, Card, Group, Label, Layout, Link, Region, Rule, Shape
from pweza.diagrams.containment import nested_layout
from pweza.diagrams.cutoffs import Track, cutoff_layout
from pweza.diagrams.dials import gauge_layout
from pweza.diagrams.hierarchies import Node, tree_layout
from pweza.diagrams.intersections import overlap_layout
from pweza.diagrams.layout import inches_to_millimetres, millimetres_to_inches
from pweza.diagrams.networks import Tap, network_layout
from pweza.diagrams.pathways import Lane, lanes_layout
from pweza.diagrams.procedures import Stage, Step, flowchart_layout, procedure_layout
from pweza.diagrams.progressions import Waypoint, progression_layout
from pweza.diagrams.rollouts import rollout_layout
from pweza.diagrams.routing import routes_layout
from pweza.diagrams.schedules import Bar, Milestone, timeline_layout
from pweza.diagrams.sidebyside import contrast_layout
from pweza.diagrams.stacking import stack_layouts

__all__ = [
    "Badge",
    "Bar",
    "Block",
    "Canvas",
    "Card",
    "Group",
    "Label",
    "Lane",
    "Layout",
    "Link",
    "Milestone",
    "Node",
    "PlotArea",
    "Region",
    "Rule",
    "Shape",
    "Stage",
    "Station",
    "Step",
    "Tap",
    "Track",
    "Waypoint",
    "canvas",
    "chain",
    "chain_layout",
    "checklist",
    "checklist_layout",
    "compose",
    "contrast",
    "contrast_layout",
    "cutoff",
    "cutoff_layout",
    "draw_badge",
    "draw_bracket",
    "draw_card",
    "draw_curved_arrow",
    "draw_gradient",
    "draw_icon",
    "draw_layout",
    "draw_leader",
    "draw_line",
    "draw_pill",
    "fit_size",
    "flow",
    "flow_layout",
    "flowchart",
    "flowchart_layout",
    "gauge",
    "gauge_layout",
    "icon",
    "icon_names",
    "inches_to_millimetres",
    "lanes",
    "lanes_layout",
    "millimetres_to_inches",
    "nested",
    "nested_layout",
    "network",
    "network_layout",
    "overlap",
    "overlap_layout",
    "procedure",
    "procedure_layout",
    "progression",
    "progression_layout",
    "rollout",
    "rollout_layout",
    "routes",
    "routes_layout",
    "stack",
    "stack_layout",
    "stack_layouts",
    "timeline",
    "timeline_layout",
    "tree",
    "tree_layout",
]

DRAWING = {
    "PlotArea": "plotarea",
    "draw_badge": "badges",
    "draw_bracket": "lines",
    "draw_card": "badges",
    "draw_curved_arrow": "lines",
    "draw_gradient": "fills",
    "draw_leader": "lines",
    "draw_line": "lines",
    "draw_pill": "badges",
    "fit_size": "typesetting",
    "Canvas": "sheet",
    "canvas": "sheet",
    "draw_icon": "icons",
    "draw_layout": "scene",
    "icon": "icons",
    "icon_names": "icons",
    "chain": "illustrations",
    "checklist": "sequences",
    "compose": "composition",
    "contrast": "comparisons",
    "progression": "illustrations",
    "cutoff": "illustrations",
    "rollout": "illustrations",
    "routes": "sequences",
    "tree": "illustrations",
    "flow": "sequences",
    "gauge": "measures",
    "lanes": "comparisons",
    "nested": "comparisons",
    "overlap": "comparisons",
    "network": "illustrations",
    "timeline": "measures",
    "flowchart": "sequences",
    "procedure": "sequences",
    "flow_layout": "arrange",
    "stack": "sequences",
    "stack_layout": "arrange",
}


def __getattr__(name: str) -> Any:
    """Load the drawing code on first use, so the layout components import without matplotlib.

    Args:
        name: The attribute asked for.

    Returns:
        The function or class of that name.

    Raises:
        AttributeError: For any other name.
    """
    if name in DRAWING:
        from importlib import import_module

        return getattr(import_module(f"pweza.diagrams.{DRAWING[name]}"), name)
    raise AttributeError(f"module 'pweza.diagrams' has no attribute {name!r}")
