"""Tests of how the bundled typefaces reach lets-plot output."""

import os
import re
import subprocess
import sys

import pandas as pd
import pytest

import pweza as pw
from pweza.engines.fontfaces import bundled_file, embed_fonts, fontconfig_file, subset_face

pytestmark = pytest.mark.unit

SVG = (
    "<svg><style>.title{font-weight: bold;font-style: normal;font-family: Jost;}"
    ".axis{font-weight: normal;font-family: Libre Franklin;}.other{font-weight: normal;font-family: Arial;}</style>"
    '<text class="title">Load</text><text class="axis">Hour</text></svg>'
)


@pytest.mark.parametrize(
    ("family", "weight", "name"),
    [
        ("Jost", "bold", "Jost-SemiBold.ttf"),
        ("Libre Franklin", "normal", "LibreFranklin-Regular.ttf"),
        ("Inter", "bold", "Inter-SemiBold.otf"),
    ],
)
def test_a_family_and_weight_resolve_to_their_bundled_file(family, weight, name):
    found = bundled_file(family, weight)
    assert found is not None and found.name == name


def test_a_family_that_is_not_bundled_has_no_file():
    assert bundled_file("Arial", "normal") is None


def test_a_subset_font_holds_only_the_glyphs_asked_for_and_is_small():
    path = bundled_file("Jost", "bold")
    assert path is not None
    assert len(subset_face(path, "Load")) < path.stat().st_size / 5


def test_embedding_adds_a_face_for_each_bundled_family_and_weight_in_use():
    embedded = embed_fonts(SVG)
    faces = re.findall(r"@font-face\{font-family:'([^']+)';font-weight:(\d+)", embedded)
    assert sorted(faces) == [("Jost", "700"), ("Libre Franklin", "400")]
    assert embedded.startswith("<svg><style>@font-face") and "Arial" not in embedded.split("</style>")[0][:100]


def test_a_document_without_a_bundled_family_is_returned_unchanged():
    plain = "<svg><style>.a{font-weight: normal;font-family: Arial;}</style><text>x</text></svg>"
    assert embed_fonts(plain) == plain


def test_a_lets_plot_svg_carries_its_fonts(tmp_path):
    frame = pd.DataFrame({"hour": range(5), "load": range(5)})
    written = pw.save(pw.line(frame, "hour", "load", title="Load", backend="letsplot"), tmp_path / "chart.svg")
    assert "@font-face" in written.read_text(encoding="utf-8")


def test_the_fontconfig_file_adds_the_bundled_folder():
    assert "pweza/fonts" in fontconfig_file().read_text(encoding="utf-8")


def test_a_lets_plot_png_is_drawn_with_the_bundled_fonts_in_a_fresh_process(tmp_path):
    code = (
        "import os, pandas as pd, pweza as pw;"
        "frame = pd.DataFrame({'hour': range(5), 'load': range(5)});"
        f"pw.save(pw.line(frame, 'hour', 'load', title='Load', backend='letsplot'), r'{tmp_path / 'chart.png'}');"
        "print(os.environ['FONTCONFIG_FILE'])"
    )
    environment = {key: value for key, value in os.environ.items() if key != "FONTCONFIG_FILE"}
    result = subprocess.run(  # noqa: S603 - runs this interpreter on a fixed snippet
        [sys.executable, "-c", code], capture_output=True, text=True, env=environment, check=True
    )
    assert result.stdout.strip().endswith("fonts.conf") and (tmp_path / "chart.png").stat().st_size > 1000
