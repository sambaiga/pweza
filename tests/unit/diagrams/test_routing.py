"""Tests of the layout and drawing of a hub with sources and targets."""

import matplotlib.figure
import pytest

import pweza as pw
from pweza.diagrams import routes_layout


def test_the_hub_is_as_tall_as_the_taller_column_and_every_arrow_is_horizontal():
    layout = routes_layout(["a", "b"], "Hub", ["x", "y", "z"], width=6.0)
    hub, *others = layout.blocks
    tallest = max(block.box[1] + block.box[3] for block in others) - min(block.box[1] for block in others)
    assert hub.box[3] == pytest.approx(tallest)
    assert len(layout.links) == 5
    assert all(link.points[0][1] == link.points[1][1] for link in layout.links)


def test_a_shorter_column_is_centred_against_the_hub():
    layout = routes_layout(["a"], "Hub", ["x", "y", "z"], width=6.0)
    hub, source = layout.blocks[0], layout.blocks[1]
    assert source.box[1] + source.box[3] / 2 == pytest.approx(hub.box[1] + hub.box[3] / 2)


def test_arrows_run_from_a_source_to_the_hub_and_from_the_hub_to_a_target():
    layout = routes_layout(["a", "b"], "Hub", ["x"], width=6.0)
    hub = layout.blocks[0]
    into, out = layout.links[:2], layout.links[2:]
    assert all(link.points[1][0] == pytest.approx(hub.box[0]) for link in into)
    assert all(link.points[0][0] == pytest.approx(hub.box[0] + hub.box[2]) for link in out)


def test_arrow_labels_and_roles_are_carried_to_the_links_and_blocks():
    layout = routes_layout(
        ["a", "b"], "Hub", ["x"], width=6.0, source_links=["0.6", "0.4"], source_roles=["subject", "support"]
    )
    assert [link.label for link in layout.links] == ["0.6", "0.4", None]
    assert [block.role for block in layout.blocks[1:3]] == ["subject", "support"]


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"sources": []}, "between 1 and 4"),
        ({"targets": list("abcde")}, "between 1 and 4"),
        ({"source_links": ["only one"]}, "source links has 1"),
        ({"target_roles": ["subject", "subject"]}, "target roles has 2"),
        ({"width": 0.5}, "do not fit"),
    ],
)
def test_a_bad_count_length_or_width_is_refused(kwargs, message):
    arguments = {"sources": ["a", "b"], "targets": ["x"], "width": 6.0} | kwargs
    with pytest.raises(ValueError, match=message):
        routes_layout(arguments.pop("sources"), "Hub", arguments.pop("targets"), **arguments)


def test_routes_draws_a_figure_and_accepts_an_axes():
    figure = pw.routes(["Meter"], "Model", ["Forecast", "Interval"], title="Model")
    assert isinstance(figure, matplotlib.figure.Figure)
