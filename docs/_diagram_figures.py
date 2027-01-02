"""Block diagrams for the documentation examples, of a workflow, a split, a gate, a screening and a procedure."""

import pweza as pw
from pweza.diagrams import Node, Stage, Station, Step, Tap, Track, Waypoint
from pweza.diagrams.arrange import flow_layout
from pweza.diagrams.chains import chain_layout
from pweza.diagrams.progressions import progression_layout


def workflow_diagrams() -> dict[str, object]:
    """Diagrams of how a piece of machine learning work proceeds and what guards it.

    Returns:
        Figure name to figure.
    """
    return {
        "diagram-workflow": pw.flow(
            ["Frame the problem", "Prepare the data", "Select a model", "Train", "Evaluate"],
            icons=["bullseye", "database", "diagram-3", "gear", "graph-up-arrow"],
            highlight=4,
            links=["gather", "choose", "fit", "score"],
            title="The steps of a forecasting project",
            subtitle="Evaluation decides whether to return to an earlier step",
            width=6.6,
        ),
        "diagram-split": pw.contrast(
            flow_layout(["Shuffled rows", "Train and test mixed"], width=3.2),
            flow_layout(["Ordered in time", "Train, then test"], width=3.2),
            headings=("Random split", "Temporal split"),
            verdicts=("The future leaks into training", "The test set is the model's future"),
            tones=("highlight", "subject"),
            gap=0.3,
        ),
        "diagram-gates": pw.flowchart(
            [
                Stage("Commit", "git", "work", "Stage and commit", "git commit -m"),
                Stage("Hooks", "shield-check", "check", "Run the hooks", "Format, lint, types"),
                Stage("Sealed", "check2-circle", "result", "Commit recorded", "Clean code and a valid message"),
            ],
            exits={1: ("Fix", "the hook failed")},
            branches=True,
            width=6.0,
        ),
        "diagram-contract": pw.flow(
            ["Raw frame", "Schema", "Validated frame"],
            icons=["table", "file-earmark-check", "check2-circle"],
            highlight=1,
            links=["validate", "pass"],
            title="A schema is a contract",
            subtitle="Types and bounds are stated before any analysis runs",
            width=6.0,
        ),
    }


def flagged_rules() -> list[str]:
    """The names of the three simulated detection rules of the overlap diagram.

    Returns:
        The rule names.
    """
    return ["Voltage rule", "Load-shape rule", "Statistical rule"]


def flagged_counts() -> dict[tuple[str, ...], int]:
    """Simulated counts of the households that exactly the named rules flagged.

    Returns:
        Region to count, for the seven regions of three rules.
    """
    voltage, load, statistical = flagged_rules()
    return {
        (voltage,): 18,
        (load,): 25,
        (statistical,): 12,
        (voltage, load): 9,
        (voltage, statistical): 4,
        (load, statistical): 6,
        (voltage, load, statistical): 3,
    }


def screening_diagrams() -> dict[str, object]:
    """Diagrams of how a review screens its records and how a number of groups is chosen.

    Returns:
        Figure name to figure.
    """
    rules = flagged_rules()
    return {
        "diagram-overlap": pw.overlap(
            rules,
            flagged_counts(),
            title="Households flagged",
            subtitle="Simulated counts for three detection rules",
            width=4.2,
        ),
        "diagram-checklist": pw.checklist(
            ["Volt-Watt", "Volt-VAr", "Storage", "No action"],
            [False, False, True, True],
            title="Options for a thermal violation",
            width=3.2,
        ),
        "diagram-routes": pw.routes(
            ["Meter history", "Calendar", "Weather forecast"],
            "Quantile model",
            ["Median forecast", "90 % interval"],
            source_links=["lags", "known", "issued at t"],
            target_links=["kW", "kW"],
            title="Inputs to a model and what it returns",
            width=6.6,
        ),
        "diagram-screening": pw.stack(
            ["Records identified", "Duplicates removed", "Titles screened", "Full texts read", "Studies appraised"],
            highlight=4,
            icons=["search", "files", "filter", "file-earmark-text", "award"],
            links=["148 duplicates", "1,182 excluded", "19 not relevant", "34 below the bar"],
            title="From records to studies",
            subtitle="Each step removes the records that fail its criterion",
            width=3.0,
        ),
        "diagram-groups": pw.stack(
            [
                "Test the data for groups",
                "Build the candidate partitions",
                "Drop groups below the minimum size",
                "Rank the candidates by six indices",
                "Check the stability of the choice",
                "Require an excess over chance",
            ],
            highlight=5,
            icons=["funnel", "diagram-3", "scissors", "list-ol", "arrow-repeat", "shield-check"],
            title="Choosing the number of groups",
            subtitle="The candidates narrow to one",
            width=3.0,
        ),
        "diagram-recommend": pw.procedure(
            [
                Step("lightning-charge", "Describe", "The feeder at midday: its load, its voltage and its tariff."),
                Step("search", "Retrieve", "The most similar cases already solved, by demand shape."),
                Step("sort-down", "Rank", "The riskiest queries first, by the estimated severity."),
                Step("check2-circle", "Recommend", "The action of least expected cost for the case."),
            ],
            title="Recommending an action from past cases",
        ),
    }


def house(name: str) -> Node:
    """A leaf of the hierarchy that is a house.

    Args:
        name: Name of the house.

    Returns:
        The node.
    """
    return Node(name, icon="house")


def concept_diagrams() -> dict[str, object]:
    """Structure and process diagrams: a tree, a cutoff, two rollouts, a feeder and a supply chain.

    Returns:
        Figure name to figure.
    """
    return {
        "diagram-hierarchy": pw.tree(
            Node(
                "Substation",
                (
                    Node("Transformer A", (house("House 1"), house("House 2")), icon="plug"),
                    Node("Transformer B", (house("House 3"), house("House 4")), icon="plug"),
                ),
                icon="lightning-charge",
            ),
            levels=("Substation", "Transformer", "Customer"),
            title="Each node sums the nodes below",
            width=6.0,
        ),
        "diagram-origin": pw.cutoff(
            [
                Track("$y_{t-W+1:t}$", "History: load or sales", "graph-up", after_note="Unknown at the origin"),
                Track(
                    "$u_{t-W+1:t}$",
                    "Observed: temperature or price",
                    "sliders",
                    after_note="Measured after $t$: unavailable",
                ),
                Track("$c_{t-W+1:t+H}$", "Known: calendar or plan", "calendar3", after="known"),
                Track(
                    "$\\hat{w}_{t+1:t+H|t}$",
                    "Forecast: weather or price",
                    "cloud-sun",
                    before="none",
                    after="predicted",
                    after_note="Issued at $t$",
                ),
            ],
            before="Look-back window $W$",
            after="Horizon $H$",
            cut="Origin $t$",
            width=7.0,
        ),
        "diagram-direct": pw.rollout("direct", title="Direct", subtitle="One model for each lead time", width=5.0),
        "diagram-recursive": pw.rollout(
            "recursive", title="Recursive", subtitle="One model, applied to its own forecast", width=5.0
        ),
        "diagram-feeder": pw.network(
            Tap(
                "LV transformer",
                "transformer",
                "Net load and loading",
                "kW, and kVA as a share of the rating",
                lift=0.5,
            ),
            [
                Tap(picture="house", quantity="Household demand", unit="kW", icon="house-fill"),
                Tap(
                    picture="solar-house",
                    quantity="PV generation",
                    unit="kW",
                    icon="sun-fill",
                    tone="highlight",
                    lift=0.3,
                ),
                Tap(
                    picture="house",
                    quantity="EV charging",
                    unit="kW",
                    icon="lightning-charge-fill",
                    companion="car",
                ),
                Tap(
                    picture="house",
                    quantity="Voltage at the customer",
                    unit="pu, between 0.94 and 1.10",
                    align="right",
                    lift=0.3,
                ),
            ],
            width=7.0,
        ),
        "diagram-supply-chain": pw.compose(
            [
                chain_layout(
                    [
                        Station("Supplier", picture="crates"),
                        Station(
                            "Factory", picture="factory", quantity="Orders of the factory", unit="units of material"
                        ),
                        Station(
                            "Warehouse",
                            picture="warehouse",
                            quantity="Orders of the warehouse",
                            unit="units of product",
                        ),
                        Station("Shop", picture="shop", quantity="Orders of the shops", unit="units of product"),
                        Station(
                            "Customers", picture="people", quantity="Purchases of customers", unit="units of product"
                        ),
                    ],
                    lead="lead time",
                    goods_icon="truck",
                    title="A retail supply chain",
                    width=7.0,
                ),
                progression_layout(
                    [
                        Waypoint("Short term", "Weeks: replenishment", "truck"),
                        Waypoint("Medium term", "Months: materials and production", "gear"),
                        Waypoint("Long term", "Years: assortment and capacity", "building"),
                    ],
                    width=7.0,
                    title="Horizon of the forecast",
                ),
            ]
        ),
        "diagram-progression": pw.progression(
            [
                Waypoint("Very short term", "Minutes to an hour: operation", "clock"),
                Waypoint("Short term", "An hour to a week: scheduling", "calendar3"),
                Waypoint("Medium term", "A week to a year: maintenance", "calendar-week"),
                Waypoint("Long term", "Years: planning", "graph-up"),
            ],
            title="Horizon of the forecast",
            width=7.0,
        ),
    }
