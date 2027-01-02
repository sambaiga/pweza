"""Tests of the layout of a chain of sites."""

import pytest

from pweza.diagrams import Station, chain_layout

pytestmark = pytest.mark.unit

SITES = [
    Station("Supplier", "box-seam"),
    Station("Factory", "building-gear", "Orders of the factory", "units"),
    Station("Shop", "shop", "Orders of the shops", "units"),
]


def test_each_site_has_an_icon_and_a_name_on_the_same_vertical():
    layout = chain_layout(SITES, width=5.0)
    assert len(layout.badges) == 3
    names = {label.text: label.position[0] for label in layout.labels}
    assert [badge.centre[0] for badge in layout.badges] == pytest.approx([names[s.name] for s in SITES])


def test_goods_arrows_run_forward_and_order_arrows_back_only_between_sites_with_demands():
    layout = chain_layout(SITES, width=5.0, goods="goods", orders="orders")
    forward = [link for link in layout.links if link.points[0][0] < link.points[1][0]]
    backward = [link for link in layout.links if link.points[0][0] > link.points[1][0]]
    assert len(forward) == 2 and len(backward) == 1
    assert forward[0].label == "goods" and backward[0].label == "orders"


def test_only_sites_with_a_demand_get_a_dot_a_dotted_line_and_a_heading():
    layout = chain_layout(SITES, width=5.0)
    assert len(layout.shapes) == 2
    assert sum(rule.dashed for rule in layout.rules) == 2
    assert "Orders of the shops" in " ".join(label.text for label in layout.labels).replace("\n", " ")


def test_the_lead_word_is_written_under_each_goods_arrow_and_the_goods_run_above_the_ground_line():
    layout = chain_layout(SITES, width=5.0, lead="lead time")
    assert sum(label.text == "lead time" for label in layout.labels) == 2
    ground = next(rule for rule in layout.rules if not rule.dashed)
    assert all(badge.centre[1] > ground.start[1] for badge in layout.badges)


def test_a_chain_without_demands_is_shorter_and_a_title_adds_a_header():
    plain = chain_layout([Station("a", "box"), Station("b", "shop")], width=3.0)
    assert plain.height < chain_layout(SITES, width=5.0).height
    assert chain_layout(SITES, width=5.0, title="T").height > chain_layout(SITES, width=5.0).height


def test_too_few_or_too_many_sites_and_a_long_word_are_refused():
    with pytest.raises(ValueError, match="between 2 and 6"):
        chain_layout(SITES[:1], width=5.0)
    with pytest.raises(ValueError, match="between 2 and 6"):
        chain_layout([Station(str(index), "box") for index in range(7)], width=9.0)
    with pytest.raises(ValueError, match="word"):
        chain_layout([Station("Extraordinarily", "box"), Station("b", "shop")], width=2.0)


PICTURES = [
    Station("Supplier", picture="crates"),
    Station("Factory", picture="factory", quantity="Orders of the factory", unit="units"),
    Station("Shop", picture="shop", quantity="Orders of the shops", unit="units"),
]


def test_a_station_named_for_a_pictogram_stands_on_the_ground_line_and_has_no_ring():
    layout = chain_layout(PICTURES, width=6.0)
    ground = layout.rules[0].start[1]
    assert not layout.badges
    assert [item.name for item in layout.pictograms] == ["crates", "factory", "shop"]
    assert all(item.base[1] == pytest.approx(ground + 0.02) for item in layout.pictograms)


def test_with_pictograms_the_forward_arrows_run_low_and_a_glyph_sits_over_each():
    layout = chain_layout(PICTURES, width=6.0, goods_icon="truck", lead="lead time")
    ground = layout.rules[0].start[1]
    forward = [link for link in layout.links if link.points[0][0] < link.points[1][0]]
    assert len(forward) == 2 and all(0 < link.points[0][1] - ground < 0.2 for link in forward)
    assert [glyph.icon for glyph in layout.glyphs] == ["truck", "truck"]
    assert all(glyph.centre[1] > forward[0].points[0][1] for glyph in layout.glyphs)


def test_with_pictograms_the_lead_word_is_on_the_row_of_the_names():
    layout = chain_layout(PICTURES, width=6.0, lead="lead time")
    name_row = next(label.position[1] for label in layout.labels if label.text == "Supplier")
    leads = [label for label in layout.labels if label.text == "lead time"]
    assert len(leads) == 2 and all(label.position[1] == pytest.approx(name_row) for label in leads)


def test_with_pictograms_the_order_arrows_clear_the_tallest_pictogram():
    layout = chain_layout(PICTURES, width=6.0)
    backward = [link for link in layout.links if link.points[0][0] > link.points[1][0]]
    top = max(item.base[1] + item.height for item in layout.pictograms)
    assert all(link.points[0][1] > top for link in backward)


def test_a_chain_of_rings_has_no_pictograms_or_glyphs():
    layout = chain_layout(SITES, width=5.0)
    assert not layout.pictograms and not layout.glyphs


def test_an_unknown_picture_and_a_station_with_neither_icon_nor_picture_are_refused():
    with pytest.raises(ValueError, match="castle"):
        chain_layout([Station("a", picture="castle"), Station("b", "box")], width=4.0)
    with pytest.raises(ValueError, match="icon or a picture"):
        chain_layout([Station("a"), Station("b", "box")], width=4.0)


def test_with_rings_the_lead_word_does_not_overlap_the_glyph_over_the_arrow():
    layout = chain_layout(SITES, width=6.0, goods_icon="truck", lead="lead time")
    glyph_height = layout.glyphs[0].centre[1]
    lead_height = next(label.position[1] for label in layout.labels if label.text == "lead time")
    assert glyph_height - lead_height > 0.15
