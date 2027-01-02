"""Tests of the layout of a network: a source, a trunk and the taps along it."""

import pytest

from pweza.diagrams import Tap, network_layout

pytestmark = pytest.mark.unit

SOURCE = Tap("Transformer", "transformer", "Net load", "kW")
TAPS = [
    Tap("A", "house", "Demand", "kW", icon="house-fill"),
    Tap("B", "solar-house", "Generation", "kW", icon="sun-fill", tone="highlight", lift=0.3),
    Tap("C", "house", "Charging", "kW", companion="car"),
]


def test_the_source_and_every_tap_stand_on_the_ground_line():
    layout = network_layout(SOURCE, TAPS, width=6.0)
    ground = layout.rules[0].start[1]
    assert [item.name for item in layout.pictograms if item.height > 0.3] == [
        "transformer",
        "house",
        "solar-house",
        "house",
    ]
    assert all(item.base[1] == pytest.approx(ground + 0.02) for item in layout.pictograms)


def test_the_source_is_as_tall_as_the_trunk_so_that_its_coil_is_on_the_trunk():
    layout = network_layout(SOURCE, TAPS, width=6.0)
    trunk = layout.rules[1].start[1]
    source = layout.pictograms[0]
    assert source.base[1] + 0.88 * source.height == pytest.approx(trunk, abs=0.03)


def test_each_tap_is_joined_to_the_trunk_by_a_drop_from_its_roof_and_has_a_dot_on_the_trunk():
    layout = network_layout(SOURCE, TAPS, width=6.0)
    trunk = layout.rules[1].start[1]
    drops = [rule for rule in layout.rules if rule.dashed and rule.end[1] < trunk and rule.start[1] < rule.end[1]]
    assert len(drops) == 3 and all(rule.end[1] == pytest.approx(trunk - 0.05) for rule in drops)
    assert len(layout.shapes) == 3 and all(shape.box[1] + 0.05 == pytest.approx(trunk) for shape in layout.shapes)


def test_a_lift_stages_a_quantity_higher_and_makes_the_diagram_taller():
    flat = network_layout(SOURCE, [Tap(quantity="Demand", unit="kW")], width=5.0)
    lifted = network_layout(SOURCE, [Tap(quantity="Demand", unit="kW", lift=0.4)], width=5.0)
    assert lifted.height == pytest.approx(flat.height + 0.4)
    bold = lambda layout: max(label.position[1] for label in layout.labels if label.text == "Demand")  # noqa: E731
    assert bold(lifted) - bold(flat) == pytest.approx(0.4)


def test_a_right_aligned_quantity_ends_at_its_line_and_a_left_aligned_one_starts_at_it():
    layout = network_layout(SOURCE, [Tap(quantity="Left"), Tap(quantity="Right", align="right")], width=6.0)
    by_text = {label.text: label for label in layout.labels}
    lines = sorted(rule.start[0] for rule in layout.rules if rule.dashed and rule.start[1] > layout.rules[1].start[1])
    assert by_text["Left"].position[0] > lines[0] and by_text["Left"].align == "left"
    assert by_text["Right"].position[0] < lines[1] and by_text["Right"].align == "right"


def test_a_tap_with_a_glyph_and_a_companion_has_each():
    layout = network_layout(SOURCE, TAPS, width=6.0)
    assert [glyph.icon for glyph in layout.glyphs] == ["house-fill", "sun-fill"]
    assert "car" in [item.name for item in layout.pictograms]


def test_the_source_has_an_arrow_down_to_it_when_it_has_a_quantity():
    layout = network_layout(SOURCE, TAPS, width=6.0)
    (arrow,) = layout.links
    assert arrow.points[0][1] > arrow.points[1][1]
    assert not network_layout(Tap(picture="transformer"), TAPS, width=6.0).links


@pytest.mark.parametrize(
    ("taps", "pattern"),
    [
        ([], "between 1 and 6"),
        ([Tap(picture="castle")], "castle"),
        ([Tap(tone="ink")], "tone"),
        ([Tap(align="centre")], "alignment"),
        (
            [Tap(quantity="Extraordinarilylongquantitywithoutanybreakatall")],
            "fit",
        ),
    ],
)
def test_a_wrong_tap_count_pictogram_tone_alignment_or_text_is_refused(taps, pattern):
    with pytest.raises(ValueError, match=pattern):
        network_layout(SOURCE, taps, width=4.0)
