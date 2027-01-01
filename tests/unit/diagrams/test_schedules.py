from matplotlib.backends.backend_agg import FigureCanvasAgg
import matplotlib.figure
import pytest

import pweza as pw
from pweza.diagrams import Bar, Milestone, timeline_layout


def test_bars_milestones_and_a_tail_each_become_a_shape():
    layout = timeline_layout([Bar("Build", 0, 3, (3, 8)), Bar("Run", 2, 9)], [Milestone(3.0, "Done")], width=6.0)
    assert len(layout.shapes) == 2 + 1 + 1
    assert [shape.kind for shape in layout.shapes].count("bar") == 3


def test_a_bar_is_drawn_at_the_position_of_its_period():
    layout = timeline_layout([Bar("A", 0, 4), Bar("B", 8, 12)], width=6.0)
    first, second = (shape for shape in layout.shapes if shape.kind == "bar")
    unit = first.box[2] / 4
    assert second.box[0] - first.box[0] == pytest.approx(8 * unit)
    assert second.box[2] == pytest.approx(4 * unit)


def test_spans_are_shaded_in_turn_and_named():
    layout = timeline_layout([Bar("A", 0, 4)], width=6.0, spans=4)
    assert len(layout.cards) == 2
    assert {"Year 1", "Year 4"} <= {label.text for label in layout.labels}


def test_a_milestone_near_the_right_edge_stays_inside_the_diagram():
    layout = timeline_layout([Bar("A", 0, 4)], [Milestone(15.9, "Handover and replication")], width=6.0)
    label = next(item for item in layout.labels if item.text.startswith("Handover"))
    assert label.align == "right" and label.position[0] <= 6.0


@pytest.mark.parametrize(
    ("bars", "milestones", "message"),
    [
        ([Bar("Late", 0, 20)], [], "outside 0 to 16"),
        ([Bar("Backwards", 5, 3)], [], "bar 'Backwards'"),
        ([Bar("A", 0, 4, (3, 40))], [], "bar 'A'"),
        ([Bar("A", 0, 4)], [Milestone(17, "Far")], "milestone 'Far'"),
    ],
)
def test_what_lies_outside_the_time_axis_is_refused(bars, milestones, message):
    with pytest.raises(ValueError, match=message):
        timeline_layout(bars, milestones, width=6.0)


def test_the_builder_draws_a_figure():
    assert isinstance(pw.timeline([Bar("A", 0, 4)], [Milestone(2, "Half")], title="Plan"), matplotlib.figure.Figure)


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
            pw.timeline(
                [Bar("WP1 Data foundation", 0, 3), Bar("WP2", 2, 9)],
                [Milestone(0.2, "Early evidence"), Milestone(15.8, "Handover and replication")],
                width=6.3,
            ),
            6.3,
        )
        == []
    )


def test_milestone_labels_alternate_over_two_tiers_in_order_of_position():
    from pweza.diagrams.schedules import MILESTONE_TIER, milestone_marks

    dots, notes = milestone_marks(
        [Milestone(5.0, "Later"), Milestone(1.0, "First"), Milestone(3.0, "Middle")],
        left=1.0,
        unit=0.5,
        line=1.0,
        width=6.0,
    )
    assert [note.text for note in notes] == ["First", "Middle", "Later"] and len(dots) == 3
    heights = [note.position[1] for note in notes]
    assert heights[0] == heights[2] and heights[0] - heights[1] == pytest.approx(MILESTONE_TIER)


def test_a_milestone_near_the_right_edge_keeps_its_label_inside_the_diagram():
    from pweza.diagrams.schedules import milestone_marks

    _, notes = milestone_marks([Milestone(8.0, "Edge")], left=1.0, unit=0.5, line=1.0, width=5.0)
    assert notes[0].align == "right" and notes[0].position[0] < 5.0
