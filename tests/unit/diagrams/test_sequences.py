"""Tests of the diagrams that read in order: flow, stack, procedure and flowchart."""

import matplotlib.figure
import pytest

from pweza.diagrams.procedures import Stage, Step
from pweza.diagrams.sequences import flow, flowchart, procedure, stack

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "figure",
    [
        flow(["Data", "Model", "Forecast"], highlight=1),
        stack(["Application", "Library", "Engine"], highlight=0),
        procedure([Step("gear", "Fit", "Train the model."), Step("graph-up-arrow", "Forecast", "Quantiles.")]),
        flowchart(
            [Stage("Data", "database", "work", "Collect", "Meters"), Stage("Use", "bullseye", "result", "Act", "")]
        ),
    ],
    ids=["flow", "stack", "procedure", "flowchart"],
)
def test_each_sequence_diagram_returns_a_figure(figure):
    assert isinstance(figure, matplotlib.figure.Figure)


def test_a_flow_with_a_highlight_outside_its_steps_is_refused():
    with pytest.raises(ValueError, match="highlight"):
        flow(["a", "b"], highlight=5)
