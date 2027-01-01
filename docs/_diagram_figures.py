"""Block diagrams for the documentation examples, rebuilt from diagrams of a course, a review and a study."""

import pweza as pw
from pweza.diagrams import Node, Site, Stage, Step
from pweza.diagrams.arrange import flow_layout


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


def study_diagrams() -> dict[str, object]:
    """Diagrams of how a review screens its records and how a study chooses a number of groups.

    Returns:
        Figure name to figure.
    """
    return {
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
    """Diagrams of forecasting ideas: a hierarchy, what is known at the origin, two strategies, a feeder and a chain.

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
        "diagram-origin": pw.information(
            ("History", "Load and weather observed up to the origin"),
            ("Known future", "Calendar and weather forecast"),
            ("Unknown", "Load to be forecast"),
            title="What is known when the forecast is made",
            subtitle="Only the left two segments may be used as inputs",
            width=6.0,
        ),
        "diagram-direct": pw.strategy(
            "direct", title="The direct strategy", subtitle="One model for each horizon", width=5.0
        ),
        "diagram-recursive": pw.strategy(
            "recursive", title="The recursive strategy", subtitle="One model, its forecast fed back", width=5.0
        ),
        "diagram-feeder": pw.chain(
            [
                Site("Substation", "lightning-charge", "Load of the substation", "kW"),
                Site("Feeder", "plug", "Load of the feeder", "kW"),
                Site("Houses", "house", "Load of the houses", "kW"),
            ],
            goods="power",
            orders="demand",
            title="A low-voltage feeder",
            width=5.5,
        ),
        "diagram-supply-chain": pw.chain(
            [
                Site("Supplier", "box-seam"),
                Site("Factory", "building-gear", "Orders of the factory", "units of material"),
                Site("Depot", "boxes", "Orders of the depot", "units of product"),
                Site("Shop", "shop", "Orders of the shops", "units of product"),
                Site("Shoppers", "people", "Purchases of shoppers", "units of product"),
            ],
            lead="lead time",
            title="A retail supply chain",
            width=6.8,
        ),
    }
