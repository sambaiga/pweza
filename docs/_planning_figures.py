"""Diagrams of plans and measures for the documentation: lanes, a timeline, sets, a gauge, a chain and a canvas."""

from matplotlib import pyplot

import pweza as pw
from pweza.diagrams import Bar, Lane, Milestone, Station

LOADING_PERCENT = 82.0
LOADING_LIMIT = 100.0
NET_EXPORT = 1.8  # simulated export of the solar panels, in inches of arrow
NET_LOW_DEMAND = 0.4
NET_HIGH_DEMAND = 1.5


def planning_diagrams() -> dict[str, object]:
    """Diagrams of how a practice changes, when the work happens and how the sets of methods nest.

    Returns:
        Figure name to figure.
    """
    return {
        "diagram-lanes": pw.lanes(
            [
                Lane(
                    "Upgrades",
                    "tools",
                    "Sized on the peak of the last winter.",
                    "Sized on a probabilistic forecast of the peak.",
                    "Network planner",
                ),
                Lane(
                    "Tariffs",
                    "cash-coin",
                    "One rate through the day.",
                    "Rates that follow the forecast peaks.",
                    "Regulator",
                    "highlight",
                ),
            ],
            headings=("Today", "What the forecast changes", "Who takes the decision"),
            conditions_title="What must be in place",
            conditions=["Smart meter coverage", "Regulator approval", "Data sharing agreement"],
            title="From a peak rule to a forecast",
        ),
        "diagram-timeline": pw.timeline(
            [
                Bar("Meter data", 0, 4, (4, 12)),
                Bar("Forecast models", 3, 10),
                Bar("Pilot feeders", 8, 12),
            ],
            [
                Milestone(3.5, "Clean meter history"),
                Milestone(7.0, "Models validated"),
                Milestone(11.0, "Pilot report"),
            ],
            spans=3,
            per_span=4,
            title="A three-year programme",
        ),
        "diagram-nested": pw.nested(
            ["Forecasting", "Probabilistic forecasting", "Quantile regression"],
            overlap=("Decision making", "Acts on the forecast"),
            width=5.0,
        ),
        "diagram-gauge": pw.gauge(
            LOADING_PERCENT,
            limit=LOADING_LIMIT,
            span=(0.0, 120.0),
            band=(60.0, 90.0),
            label=f"{LOADING_PERCENT:.0f} % of the rating",
            title="Loading of a transformer",
            subtitle="Simulated value at the evening peak",
        ),
        "diagram-chain": pw.chain(
            [
                Station("Plant", icon="lightning-charge"),
                Station("Grid", icon="diagram-3", quantity="Dispatch of the grid", unit="MW"),
                Station("Feeder", icon="plug", quantity="Load of the feeder", unit="kW"),
                Station("Customers", icon="house", quantity="Demand of customers", unit="kW"),
            ],
            goods="energy",
            orders="demand",
            lead="delay",
            goods_icon="lightning-charge",
            title="From generation to demand",
        ),
    }


def drawing_diagrams() -> dict[str, object]:
    """A diagram of one's own, drawn on a canvas with the drawing helpers.

    Returns:
        Figure name to figure.
    """
    sheet = pw.canvas(6.3, 2.4)
    sheet.header("Reading a forecast card", "Each shape is one canvas method")
    sheet.card((0.2, 0.15, 3.4, 1.55), role="subject")
    sheet.badge((0.65, 1.3), "graph-up-arrow")
    sheet.pill((1.05, 1.15, 1.3, 0.3), "P10 to P90")
    sheet.gradient((0.5, 0.65, 2.8, 0.2), "#E0EEF5", "#0369A1", vertical=False, zorder=2)
    sheet.bracket((0.5, 0.4), (3.3, 0.4))
    sheet.block((4.2, 0.35, 1.9, 0.75), "Dispatch the battery", role="highlight")
    sheet.leader((3.3, 0.75), (4.2, 0.75))
    sheet.curved_arrow((5.1, 1.2), (2.5, 1.3), bend=0.3, role="highlight")
    small = pw.canvas(6.3, 2.0)
    small.header("Forecast and decision", "Two stages, one result")
    small.block((0.2, 0.4, 2.0, 0.9), "Quantile forecast")
    small.block((3.0, 0.4, 2.0, 0.9), "Dispatch decision", role="highlight")
    small.arrow([(2.2, 0.85), (3.0, 0.85)], label="quantiles")
    small.chip((5.1, 1.35), 1)
    figure, axes = pyplot.subplots(figsize=(8, 3))
    axes.set_xlim(0, 8)
    axes.set_ylim(0, 3)
    pw.flow(["Data", "Model"], width=3.0, axes=axes, origin=(4.5, 0.5))
    flows = pw.canvas(6.3, 3.0)
    flows.header("Net injection of one house", "Simulated flows; the length and weight of an arrow show its size")
    for left, demand in ((0.2, NET_LOW_DEMAND), (3.3, NET_HIGH_DEMAND)):
        net = NET_EXPORT - demand
        flows.badge((left + 1.2, 0.45), "house-fill")
        flows.arrow(
            [(left + 0.5, 0.45), (left + 0.5, 0.45 + NET_EXPORT)], label="PV export", role="highlight", weight=2.0
        )
        flows.arrow([(left + 2.5, 0.45 + demand), (left + 2.5, 0.45)], label="Local demand", role="subject", weight=2.0)
        flows.arrow(
            [(left + 1.2, 0.8), (left + 1.2, 0.8 + net)],
            label="Net injection",
            role="muted",
            weight=1.5 + 4.5 * net / NET_EXPORT,
        )
    return {
        "diagram-net-injection": flows.figure,
        "diagram-canvas": sheet.figure,
        "diagram-sheet": small.figure,
        "diagram-pipeline": pw.flow(
            ["Meter data", "Features", "Model", "Forecast"],
            icons=["speedometer2", "sliders", "diagram-3", "graph-up-arrow"],
            highlight=2,
            links=["clean", "fit", "score"],
            title="Pipeline",
        ),
        "diagram-layers": pw.stack(["Application", "Library", "Engine"], title="Layers"),
        "diagram-on-axes": figure,
    }
