from matplotlib.backends.backend_agg import FigureCanvasAgg
import matplotlib.figure
import matplotlib.pyplot as plt
import pytest

import pweza as pw
from pweza.diagrams import Label, Layout, Stage, Step, flowchart_layout, procedure_layout
from pweza.diagrams.arrange import flow_layout
from pweza.diagrams.captions import draw_label, tone_colour
from pweza.diagrams.layout import check_words_fit
from pweza.diagrams.scene import draw_layout
from pweza.diagrams.sidebyside import combine, contrast_layout
from pweza.sizes import figure_size
from pweza.style import STANDARD_STYLE
from pweza.typefaces import EMPHASIS_WEIGHT

STEPS = [
    Step("database", "Meter data", "Half-hourly readings.", sketch=True),
    Step("gear", "Features", "Lags and calendar terms."),
    Step("graph-up", "Forecast", "Quantiles for each horizon.", sketch=True),
]
STAGES = [
    Stage("Data", "database", "work", "Collect data", "Smart meter readings"),
    Stage("Check", "shield-check", "check", "Check the fit", "Coverage on the held-out week"),
    Stage("Result", "bullseye", "result", "Use the forecast", "Dispatch decision"),
]


def drawn_texts_inside(figure, layout: Layout) -> list[str]:
    """Texts whose drawn extent leaves the width of the diagram, ignoring the heading."""
    FigureCanvasAgg(figure)
    renderer = figure.canvas.get_renderer()
    axes = figure.axes[0]
    outside = []
    for text in axes.texts:
        if not text.get_text():
            continue
        box = text.get_window_extent(renderer).transformed(axes.transData.inverted())
        if box.x0 < -0.05 or box.x1 > layout.width + 0.05:
            outside.append(text.get_text())
    return outside


def test_a_procedure_has_one_region_per_sketch_in_step_order():
    layout = procedure_layout(STEPS, width=6.0)
    assert len(layout.regions) == 2 and len(layout.badges) == 3 and len(layout.cards) >= 3
    assert layout.regions[0].box[0] < layout.regions[1].box[0]


def test_procedure_cards_share_one_height_and_fit_the_width():
    layout = procedure_layout(STEPS, width=6.0)
    heights = {round(card.box[3], 6) for card in layout.cards if card.role == "muted"}
    assert len(heights) == 1
    assert all(card.box[0] + card.box[2] <= 6.0 + 1e-9 for card in layout.cards)


def test_a_procedure_group_adds_a_name_and_a_rule():
    plain = procedure_layout(STEPS, width=6.0)
    named = procedure_layout(STEPS, width=6.0, groups=[("Training", 0, 1)])
    assert len(named.rules) == len(plain.rules) + 1
    assert "Training" in {label.text for label in named.labels}
    assert named.height > plain.height


@pytest.mark.parametrize(
    ("steps", "groups", "message"),
    [
        ([], [], "between 1 and 6 steps, got 0"),
        (STEPS * 3, [], "between 1 and 6 steps, got 9"),
        (STEPS, [("Bad", 1, 5)], "group 'Bad' runs from step 1 to 5, but there are 3 steps"),
        (STEPS, [("Backwards", 2, 1)], "group 'Backwards'"),
    ],
)
def test_a_procedure_rejects_what_cannot_be_drawn(steps, groups, message):
    with pytest.raises(ValueError, match=message):
        procedure_layout(steps, width=6.0, groups=groups)


def test_a_procedure_title_that_cannot_wrap_is_refused():
    narrow = [Step("gear", "Quantile-regression-forests", "Fit.")]
    with pytest.raises(ValueError, match="does not fit a card"):
        procedure_layout(narrow, width=1.2)


def test_a_flowchart_has_a_card_and_a_link_for_each_stage():
    layout = flowchart_layout(STAGES, width=3.5)
    assert len(layout.blocks) == 3
    assert len(layout.links) >= 3 + 2
    assert len(layout.cards) == 3


def test_a_flowchart_colours_its_blocks_by_kind():
    layout = flowchart_layout(STAGES, width=3.5)
    assert [block.role for block in layout.blocks] == ["muted", "highlight", "subject"]


def test_flowchart_exits_branches_and_groups_add_shapes():
    plain = flowchart_layout(STAGES, width=4.5)
    full = flowchart_layout(STAGES, width=6.0, exits={1: ("Refit", "the model")}, groups=[(0, 1, "Fit")], branches=True)
    assert len(full.cards) == len(plain.cards) + 1
    assert len(full.groups) == 1
    texts = {label.text for label in full.labels}
    assert {"Yes", "No", "Refit", "the model"} <= texts


@pytest.mark.parametrize(
    ("keywords", "message"),
    [
        ({"stages": []}, "at least one stage"),
        ({"exits": {7: ("A", "B")}}, "exits name stages"),
        ({"groups": [(0, 9, "Far")]}, "group"),
    ],
)
def test_a_flowchart_rejects_what_cannot_be_drawn(keywords, message):
    arguments = {"stages": STAGES, "width": 6.0} | keywords
    with pytest.raises(ValueError, match=message):
        flowchart_layout(**arguments)


def test_an_unknown_stage_kind_is_refused():
    with pytest.raises(ValueError, match="kind"):
        flowchart_layout([Stage("A", "gear", "oops", "Title", "Note")], width=3.5)


def test_a_contrast_places_the_right_side_after_the_left_and_keeps_region_order():
    left = flow_layout(["Context", "QVN"], width=2.5)
    right = flow_layout(["Context", "FPN", "QVN"], width=3.5)
    both = contrast_layout(left, right, headings=("Standard", "FPQR"), verdicts=("Fixed", "Learned"), gap=0.4)
    assert both.width == pytest.approx(2.5 + 0.4 + 3.5)
    assert len(both.blocks) == 5
    assert min(block.box[0] for block in both.blocks[2:]) >= 2.9 - 1e-9
    texts = [label.text for label in both.labels]
    assert {"Standard", "FPQR", "Fixed", "Learned"} <= set(texts)
    assert len(both.rules) == 1


def test_a_contrast_without_verdicts_is_shorter():
    left = flow_layout(["A", "B"], width=2.5)
    with_verdicts = contrast_layout(left, left, headings=("One", "Two"), verdicts=("a", "b"))
    without = contrast_layout(left, left, headings=("One", "Two"))
    assert without.height < with_verdicts.height


def test_a_negative_gap_is_refused():
    left = flow_layout(["A", "B"], width=2.5)
    with pytest.raises(ValueError, match="gap"):
        contrast_layout(left, left, headings=("One", "Two"), gap=-0.1)


def test_combine_keeps_the_inner_shapes_in_order_and_adds_its_own_labels():
    first = flow_layout(["A", "B"], width=2.5)
    second = flow_layout(["C", "D"], width=2.5).moved(3.0, 0.0)
    extra = Label((1.0, 1.0), "Note", "muted", -2.0, False, "center", "center")
    joined = combine([first, second], width=5.5, height=2.0, labels=[extra], title="Both")
    assert len(joined.blocks) == 4 and joined.labels[-1].text == "Note" and joined.title == "Both"


def test_the_gap_option_narrows_a_flow_without_changing_the_blocks():
    wide = flow_layout(["Data", "Model", "Score"], width=4.0)
    tight = flow_layout(["Data", "Model", "Score"], width=4.0, gap=0.3)
    assert tight.blocks[0].box[2] > wide.blocks[0].box[2]


def test_a_word_wider_than_its_box_is_named_in_the_error():
    check_words_fit(["Model", "Score"], 1.2, 8, "step")
    with pytest.raises(ValueError, match="the word 'Quantiles' does not fit a step"):
        check_words_fit(["Quantiles"], 0.5, 8, "step")


def test_a_flow_with_a_word_too_wide_for_its_block_is_refused_before_drawing():
    with pytest.raises(ValueError, match="does not fit a step"):
        pw.flow(["Probabilistic", "Quantile-regression"], width=2.0)


def test_text_tones_map_to_palette_colours_and_unknown_tones_are_refused():
    assert tone_colour(STANDARD_STYLE, "ink") != tone_colour(STANDARD_STYLE, "muted")
    assert tone_colour(STANDARD_STYLE, "highlight") != tone_colour(STANDARD_STYLE, "subject")
    with pytest.raises(ValueError, match="unknown text tone"):
        tone_colour(STANDARD_STYLE, "loud")


def test_draw_label_writes_the_text_at_the_anchor_in_the_tone():
    figure, axes = plt.subplots()
    draw_label(axes, STANDARD_STYLE, (1.0, 2.0), "Hello", tone="muted", bold=True, align="center")
    text = axes.texts[0]
    assert text.get_text() == "Hello" and text.get_position() == (1.0, 2.0)
    assert text.get_fontweight() == EMPHASIS_WEIGHT
    plt.close(figure)


def test_draw_layout_draws_every_kind_of_shape_on_any_axes_at_any_scale():
    layout = flowchart_layout(
        STAGES, width=6.0, exits={1: ("Refit", "the model")}, groups=[(0, 1, "Fit")], branches=True
    )
    figure, axes = plt.subplots()
    draw_layout(axes, STANDARD_STYLE, layout.scaled(25.4), scale=25.4)
    assert len(axes.patches) >= len(layout.blocks) + len(layout.cards)
    assert {"Collect data", "Refit"} <= {text.get_text() for text in axes.texts}
    plt.close(figure)


def test_the_form_builders_return_figures_and_keep_text_inside_the_diagram():
    figure = pw.procedure(STEPS, groups=[("Training", 0, 1)], title="Steps")
    assert isinstance(figure, matplotlib.figure.Figure)
    figure = pw.flowchart(STAGES, exits={1: ("Refit", "the model")}, branches=True, title="Chart")
    assert isinstance(figure, matplotlib.figure.Figure)
    layout = flowchart_layout(STAGES, width=figure_size("column")[0])
    assert drawn_texts_inside(pw.flowchart(STAGES), layout) == []


def test_a_sketch_is_called_with_the_canvas_and_the_box_of_its_region():
    seen = []
    figure = pw.procedure(STEPS, sketches=[lambda canvas, box: seen.append(box), lambda canvas, box: seen.append(box)])
    assert isinstance(figure, matplotlib.figure.Figure) and len(seen) == 2
    assert all(box[2] > 0 and box[3] > 0 for box in seen)


def test_a_contrast_draws_two_layouts_and_hands_out_the_sketch_regions():
    left = procedure_layout(STEPS[:2], width=3.0)
    right = procedure_layout(STEPS, width=4.0)
    seen = []
    figure = pw.contrast(
        left, right, headings=("Usual", "Proposed"), sketches=[lambda canvas, box: seen.append(box)] * 3
    )
    assert isinstance(figure, matplotlib.figure.Figure) and len(seen) == 3


def test_the_forms_draw_into_an_existing_axes_at_an_offset():
    figure, axes = plt.subplots()
    returned = pw.flowchart(STAGES, axes=axes, origin=(1.0, 1.0), scale=2.0)
    assert returned is axes and len(axes.patches) > 0
    plt.close(figure)


def test_the_contrast_builder_passes_its_gap_to_the_layout():
    left = flow_layout(["A", "B"], width=2.5)
    narrow = pw.contrast(left, left, headings=("One", "Two"), gap=0.1)
    wide = pw.contrast(left, left, headings=("One", "Two"), gap=1.5)
    assert narrow.get_size_inches()[0] < wide.get_size_inches()[0]
