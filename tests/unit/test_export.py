"""Tests of saving a figure, with alt text."""

import pandas as pd
import pytest

import pweza as pw

pytestmark = pytest.mark.unit

FRAME = pd.DataFrame({"hour": range(6), "load": range(6)})


def test_an_alt_text_is_written_into_an_svg_and_escaped(tmp_path):
    path = pw.save(
        pw.line(FRAME, "hour", "load", backend="matplotlib"), tmp_path / "line.svg", alt="Net load <peaks> at noon"
    )
    text = path.read_text(encoding="utf-8")
    assert "<title>Net load &lt;peaks&gt; at noon</title><desc>Net load &lt;peaks&gt; at noon</desc>" in text
    assert text.index("<title>") > text.index("<svg")


def test_an_alt_text_is_ignored_for_a_png(tmp_path):
    assert pw.save(pw.line(FRAME, "hour", "load", backend="matplotlib"), tmp_path / "line.png", alt="Ignored").exists()


def test_a_figure_that_no_chart_made_is_refused(tmp_path):
    with pytest.raises(TypeError, match="cannot save a str"):
        pw.save("not a figure", tmp_path / "x.png")


def test_a_missing_folder_is_created(tmp_path):
    path = pw.save(pw.line(FRAME, "hour", "load", backend="matplotlib"), tmp_path / "deeper" / "line.png")
    assert path.exists()


def test_an_alt_text_needs_an_svg_element(tmp_path):
    from pweza.export import add_alt_text

    not_svg = tmp_path / "plain.svg"
    not_svg.write_text("hello", encoding="utf-8")
    with pytest.raises(ValueError, match="not an SVG"):
        add_alt_text(not_svg, "text")
