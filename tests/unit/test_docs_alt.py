"""Tests of the alternative texts of the documentation figures."""

from pathlib import Path

import _alt
import pytest

pytestmark = pytest.mark.unit


def test_the_alt_text_of_an_image_directive_is_read_by_figure_name(tmp_path):
    (tmp_path / "page.md").write_text(
        "```{image} ../_static/guide/one.svg\n:alt: A line that rises\n:class: pw-figure\n```\n"
    )
    assert _alt.alt_texts(tmp_path) == {"one": "A line that rises"}


def test_a_chart_on_another_engine_shares_the_text_and_an_unnamed_figure_gets_a_text_from_its_name():
    alts = {"forest-letsplot": "Estimates with intervals"}
    assert _alt.alt_for("forest-plotnine", alts) == "Estimates with intervals"
    assert _alt.alt_for("diagram-gates", alts) == "The pweza figure diagram gates"


def test_every_figure_the_documentation_writes_has_a_text_alternative(tmp_path):
    import _gallery
    import _guide_figures

    _guide_figures.write_guide_figures(tmp_path / "guide")
    _gallery.write_gallery(tmp_path / "gallery")
    from pweza import lint

    assert lint.check_folder(tmp_path) == {}
    assert Path(tmp_path / "guide" / "forest-effects.svg").read_text().count("<desc") == 1
