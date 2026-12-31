"""Tests of the logo generator: the shapes, the icon's input checks and that the committed SVG files are current."""

import io
from pathlib import Path

from branding import make_logos
from branding.icon import IconScheme, draw_icon
from branding.logos import DARK_DISC, icon_figure, prepare_axes
from branding.shapes import BOX, MANTLE, arm_outline, bezier, tapered
from matplotlib.figure import Figure
import numpy as np
from PIL import Image
import pytest

pytestmark = pytest.mark.unit
ASSETS = Path(__file__).resolve().parents[3] / "assets" / "logo"


def test_a_bezier_curve_starts_and_ends_at_its_end_points():
    curve = bezier([(0, 0), (0, 5), (10, 5), (10, 10)], samples=11)
    assert curve[0].tolist() == [0.0, 0.0]
    assert curve[-1].tolist() == [10.0, 10.0]
    assert curve.shape == (11, 2)


def test_a_tapered_stroke_narrows_from_start_to_end():
    line = np.column_stack([np.zeros(20), np.linspace(0, 10, 20)])
    outline = tapered(line, 4.0, 1.0)
    first_width = abs(outline[0, 0] - outline[-1, 0])
    last_width = abs(outline[19, 0] - outline[20, 0])
    assert first_width == pytest.approx(4.0)
    assert last_width == pytest.approx(1.0)


def test_an_arm_outline_has_two_sides_of_equal_length():
    assert arm_outline((60, 50), (30, 90), 12.0).shape == (80, 2)


def test_the_mantle_has_one_code_for_every_vertex():
    assert MANTLE.codes is not None
    assert np.shape(MANTLE.vertices)[0] == np.shape(MANTLE.codes)[0]


def test_the_icon_needs_a_known_level_of_detail():
    figure = Figure()
    axes = figure.add_axes((0, 0, 1, 1))
    prepare_axes(axes, BOX, BOX)
    with pytest.raises(ValueError, match="detail must be 'full' or 'small'"):
        draw_icon(axes, DARK_DISC, "huge")


def test_a_scheme_without_an_edge_draws_no_outline():
    assert IconScheme("#000000", "#111111", "#FFFFFF", "#222222", "#333333", "#FFFFFF", "#000000").edge == "none"


def test_the_small_icon_draws_fewer_cards_than_the_full_one():
    def count_patches(detail):
        return len(icon_figure(DARK_DISC, detail).axes[0].patches)

    assert count_patches("small") < count_patches("full")


def test_every_file_is_built_and_the_icon_png_has_the_requested_size():
    files = make_logos.build()
    assert {"logo.svg", "logo-dark.svg", "icon.svg", "favicon.ico", "social-card.png"} <= set(files)
    assert Image.open(io.BytesIO(files["icon-512.png"])).size == (512, 512)
    assert Image.open(io.BytesIO(files["social-card.png"])).size == (1200, 630)


@pytest.mark.integration
def test_the_committed_svg_files_equal_what_the_script_builds():
    assert make_logos.main(["--check"]) == 0


@pytest.mark.integration
def test_a_changed_svg_is_reported_as_out_of_date(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(make_logos, "ASSETS", tmp_path)
    for name, content in make_logos.build().items():
        (tmp_path / name).write_bytes(content if name != "logo.svg" else b"<svg/>")
    assert make_logos.main(["--check"]) == 1
    assert "logo.svg is out of date" in capsys.readouterr().out
