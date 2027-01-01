"""Tests of the figure lint: the rules are checked on a style, a figure and a file, and save warns."""

from dataclasses import replace

import pytest

import pweza as pw
from pweza import lint
from pweza.style import PRESETS

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("name", sorted(PRESETS))
def test_every_preset_passes_its_own_lint(name):
    assert lint.check_style(name) == []


def test_text_below_seven_points_is_a_finding():
    small = replace(pw.preset("ocean"), note_size=6.0)
    assert [finding.rule for finding in lint.check_style(small)] == ["text-size"]


def test_text_and_marks_with_low_contrast_are_findings():
    base = pw.preset("ocean")
    faint = replace(base, palette=replace(base.palette, ink="#cccccc", highlight="#eeeeee"))
    assert {finding.rule for finding in lint.check_style(faint)} == {"text-contrast", "mark-contrast"}


def test_a_matplotlib_figure_with_small_text_is_a_finding_and_a_normal_one_is_not():
    import pandas as pd

    frame = pd.DataFrame({"x": [1, 2, 3], "y": [1.0, 2.0, 1.5]})
    figure = pw.line(frame, "x", "y", backend="matplotlib")
    assert lint.check_figure(figure) == []
    figure.axes[0].set_title("tiny", fontsize=5)
    assert [finding.rule for finding in lint.check_figure(figure)] == ["text-size"]


def test_a_grammar_figure_has_no_figure_findings():
    import pandas as pd

    frame = pd.DataFrame({"x": [1, 2, 3], "y": [1.0, 2.0, 1.5]})
    assert lint.check_figure(pw.line(frame, "x", "y", backend="plotnine")) == []


def test_save_warns_about_small_text_and_stays_quiet_when_lint_is_off(tmp_path):
    import pandas as pd

    frame = pd.DataFrame({"x": [1, 2, 3], "y": [1.0, 2.0, 1.5]})
    figure = pw.line(frame, "x", "y", backend="matplotlib")
    figure.axes[0].set_title("tiny", fontsize=5)
    with pytest.warns(UserWarning, match="text-size"):
        pw.save(figure, tmp_path / "a.png")
    pw.save(figure, tmp_path / "b.png", lint=False)
    assert (tmp_path / "b.png").exists()


def test_an_svg_without_a_title_and_description_is_a_finding_until_alt_is_given(tmp_path):
    import pandas as pd

    frame = pd.DataFrame({"x": [1, 2, 3], "y": [1.0, 2.0, 1.5]})
    figure = pw.line(frame, "x", "y", backend="matplotlib")
    pw.save(figure, tmp_path / "plain.svg")
    pw.save(figure, tmp_path / "described.svg", alt="A line that rises and falls")
    assert [finding.rule for finding in lint.check_svg(tmp_path / "plain.svg")] == ["alt-text", "alt-text"]
    assert lint.check_svg(tmp_path / "described.svg") == []
    assert list(lint.check_folder(tmp_path)) == ["plain.svg"]


def test_the_command_line_reports_a_missing_alt_and_passes_a_clean_folder(tmp_path, capsys):
    import pandas as pd

    frame = pd.DataFrame({"x": [1, 2, 3], "y": [1.0, 2.0, 1.5]})
    figure = pw.line(frame, "x", "y", backend="matplotlib")
    pw.save(figure, tmp_path / "plain.svg")
    assert lint.main([str(tmp_path)]) == 1
    assert "plain.svg: alt-text" in capsys.readouterr().out
    pw.save(figure, tmp_path / "plain.svg", alt="A line")
    assert lint.main([str(tmp_path)]) == 0
    assert lint.main([]) == 2
