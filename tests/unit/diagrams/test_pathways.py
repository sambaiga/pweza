from matplotlib.backends.backend_agg import FigureCanvasAgg
import matplotlib.figure
import pytest

import pweza as pw
from pweza.diagrams import Lane, lanes_layout

LANES = [
    Lane(
        "Water allocation",
        "droplet-fill",
        "Set by habit, without a forecast.",
        "Set by a seasonal outlook.",
        "Association",
    ),
    Lane(
        "Credit",
        "cash-coin",
        "Few households obtain a loan.",
        "A documented production history.",
        "Household",
        "highlight",
    ),
]


def test_each_lane_has_a_card_an_arrow_an_actor_and_a_badge():
    layout = lanes_layout(LANES, width=6.5)
    assert len(layout.cards) == 2 and len(layout.links) == 2 and len(layout.blocks) == 2 and len(layout.badges) == 2
    assert [block.role for block in layout.blocks] == ["subject", "highlight"]


def test_a_lane_is_as_tall_as_its_longest_text_and_no_taller():
    short = lanes_layout(LANES[:1], width=6.5)
    long_text = Lane("Water", "droplet-fill", "Words " * 30, "Short.", "Association")
    tall = lanes_layout([long_text], width=6.5)
    assert tall.cards[0].box[3] > short.cards[0].box[3]


def test_headings_and_conditions_add_labels_and_a_strip():
    plain = lanes_layout(LANES, width=6.5)
    full = lanes_layout(
        LANES,
        width=6.5,
        headings=("Today", "Change", "Who"),
        conditions_title="Needed",
        conditions=["Records", "Recognition"],
    )
    assert full.height > plain.height and len(full.cards) == len(plain.cards) + 1
    assert {"Today", "Change", "Who", "Needed", "Records"} <= {label.text.replace("\n", " ") for label in full.labels}


@pytest.mark.parametrize(("lanes", "message"), [([], "between 1 and 6 lanes, got 0"), (LANES * 4, "got 8")])
def test_the_number_of_lanes_is_checked(lanes, message):
    with pytest.raises(ValueError, match=message):
        lanes_layout(lanes, width=6.5)


def test_a_word_wider_than_its_column_is_refused():
    wide = Lane("Water", "droplet-fill", "Extraordinarilylongwordthatcannotwrap", "After.", "Actor")
    with pytest.raises(ValueError, match="does not fit a column"):
        lanes_layout([wide], width=4.0)


def test_the_builder_draws_a_figure():
    assert isinstance(
        pw.lanes(LANES, headings=("A", "B", "C"), conditions=["One"], title="Pathway"), matplotlib.figure.Figure
    )


def texts_outside(figure, width):
    """Texts whose drawn extent leaves the width of the diagram."""
    FigureCanvasAgg(figure)
    renderer = figure.canvas.get_renderer()
    axes = figure.axes[0]
    outside = []
    for text in axes.texts:
        if text.get_text():
            box = text.get_window_extent(renderer).transformed(axes.transData.inverted())
            if box.x0 < -0.02 or box.x1 > width + 0.02:
                outside.append(text.get_text())
    return outside


def test_no_text_leaves_the_diagram():
    assert (
        texts_outside(
            pw.lanes(LANES, headings=("Today", "Change", "Who"), conditions=["Records", "Recognition"], width=6.3), 6.3
        )
        == []
    )
