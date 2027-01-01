from matplotlib import font_manager
import matplotlib.pyplot as plt
import pytest

from pweza.engines.pyplot import heading_families, installed_families
from pweza.style import PWEZA_STYLE, STANDARD_STYLE
from pweza.typefaces import FAMILIES, font_files, register_typefaces


def test_every_family_of_the_presets_ships_with_pweza():
    names = {path.name.split("-")[0].replace("LibreFranklin", "Libre Franklin") for path in font_files()}
    assert names == set(FAMILIES)
    assert {STANDARD_STYLE.font, STANDARD_STYLE.heading_font, PWEZA_STYLE.font, PWEZA_STYLE.heading_font} <= names


def test_every_bundled_font_has_its_licence_beside_it():
    licences = [
        path for path in font_files()[0].parent.iterdir() if "LICENSE" in path.name or path.name.startswith("OFL")
    ]
    assert licences


def test_registering_makes_the_families_known_to_matplotlib_and_is_repeatable():
    assert register_typefaces() == len(font_files())
    known = {entry.name for entry in font_manager.fontManager.ttflist}
    assert set(FAMILIES) <= known
    assert register_typefaces() == len(font_files())


@pytest.mark.parametrize("style", [STANDARD_STYLE, PWEZA_STYLE], ids=lambda style: style.name)
def test_a_figure_is_set_in_the_body_and_heading_fonts_of_its_style(style):
    assert installed_families(style)[0] == style.font
    assert heading_families(style)[0] == style.heading_font


def test_the_title_of_a_matplotlib_chart_is_drawn_in_the_heading_font():
    import pandas as pd

    import pweza as pw

    figure = pw.line(pd.DataFrame({"x": [1, 2, 3], "y": [1, 2, 3]}), "x", "y", backend="matplotlib", title="Title")
    axes = figure.axes[0]
    assert axes.get_title(loc="left") == "Title"
    assert axes.title.get_fontfamily()[0] == "Jost" or axes._left_title.get_fontfamily()[0] == "Jost"
    plt.close("all")


@pytest.mark.parametrize("family", ["Libre Franklin", "Jost", "Inter", "Poppins"])
def test_every_bundled_family_resolves_the_emphasis_weight_to_its_own_file_without_a_warning(family):
    import warnings

    from matplotlib import font_manager

    from pweza.typefaces import EMPHASIS_WEIGHT, register_typefaces

    register_typefaces()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        path = font_manager.findfont(font_manager.FontProperties(family=family, weight=EMPHASIS_WEIGHT))
    assert family.replace(" ", "") in path and "SemiBold" in path
