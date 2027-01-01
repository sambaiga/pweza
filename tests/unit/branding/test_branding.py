"""Tests of the logo generator: the shapes, the mark's input checks and that the committed SVG files are current."""

import io
from pathlib import Path

from branding import make_logos
from branding.icon import DETAILS, MarkScheme, draw_mark, ellipse_points
from branding.logos import MONO_INK, ON_DARK, ON_LIGHT, icon_figure, prepare_axes, stacked
from branding.shapes import BOX, bezier, tapered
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


def test_an_ellipse_is_centred_and_reversible():
    points = ellipse_points((10, 20), (4, 2))
    assert points.mean(axis=0).tolist() == pytest.approx([10, 20])
    assert ellipse_points((10, 20), (4, 2), reverse=True)[0].tolist() == pytest.approx(points[-1].tolist())


def test_the_mark_needs_a_known_level_of_detail():
    figure = Figure()
    axes = figure.add_axes((0, 0, 1, 1))
    prepare_axes(axes, BOX, BOX)
    with pytest.raises(ValueError, match="detail must be 'full' or 'small'"):
        draw_mark(axes, ON_LIGHT, "huge")


def test_a_letter_alone_draws_no_badge():
    def count_patches(scheme):
        return len(icon_figure(scheme).axes[0].patches)

    assert count_patches(MONO_INK) == count_patches(ON_LIGHT) - 1


def test_the_small_mark_has_a_thicker_stem_and_a_bigger_eye_than_the_full_one():
    assert DETAILS["small"].stem_width > DETAILS["full"].stem_width
    assert DETAILS["small"].eye > DETAILS["full"].eye


def test_a_scheme_keeps_the_eye_as_the_only_highlight_colour():
    assert MarkScheme("#000000", "#FFFFFF", "#DC7B31").eye == ON_LIGHT.eye == ON_DARK.eye


def test_the_stacked_logo_is_taller_than_wide_enough_to_hold_the_mark_above_the_words():
    width, height = stacked(dark=False).get_size_inches()
    assert height / width > 0.9


def test_every_file_is_built_and_the_icon_png_has_the_requested_size():
    files = make_logos.build()
    assert {
        "logo.svg",
        "logo-dark.svg",
        "logo-stacked.svg",
        "icon.svg",
        "icon-dark.svg",
        "mono-ink.svg",
        "favicon.ico",
        "social-card.png",
    } <= set(files)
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
