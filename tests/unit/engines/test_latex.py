"""Tests of the LaTeX text of matplotlib figures: detection, fallback, escaping and the refusal on other engines."""

import shutil
import warnings

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.engines import latex
from pweza.errors import UnsupportedFeatureError
from pweza.labels import tex_safe

pytestmark = pytest.mark.unit

FRAME = pd.DataFrame({"hour": range(24), "net_load": np.arange(24) * 1.0})


@pytest.fixture(autouse=True)
def clean_state():
    pw.reset()
    latex.warned.clear()
    yield
    pw.reset()
    latex.warned.clear()


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("net_load 50% of peak", r"net\_load 50\% of peak"),
        ("R&D #1", r"R\&D \#1"),
        (r"$\hat{y}_{t+h}$", r"$\hat{y}_{t+h}$"),
        (r"$\hat{y}$ of net_load", r"$\hat{y}$ of net\_load"),
        ("\u221240", "$-$40"),
        ("plain", "plain"),
    ],
)
def test_text_from_data_is_escaped_and_the_math_of_the_author_is_kept(text, expected):
    assert tex_safe(text) == expected


def test_nothing_is_added_when_latex_was_not_asked_for():
    assert latex.latex_parameters(False) == ({}, False)


def test_latex_that_is_installed_sets_the_text_with_computer_modern(monkeypatch):
    monkeypatch.setattr(latex, "find_tex", lambda: True)
    parameters, typeset = latex.latex_parameters(True)
    assert typeset is True
    assert parameters["text.usetex"] is True and parameters["font.serif"] == ["Computer Modern Roman"]
    assert parameters["pgf.texsystem"] == "pdflatex" and parameters["pgf.rcfonts"] is False


def test_missing_latex_falls_back_to_computer_modern_mathtext_and_warns_once(monkeypatch):
    monkeypatch.setattr(latex, "find_tex", lambda: False)
    with pytest.warns(UserWarning, match="Install TeX Live or MacTeX"):
        parameters, typeset = latex.latex_parameters(True)
    assert typeset is False and parameters["mathtext.fontset"] == "cm" and "text.usetex" not in parameters
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        latex.latex_parameters(True)


def test_tex_is_found_in_a_usual_folder_that_the_path_lacks(monkeypatch, tmp_path):
    for program in latex.TEX_PROGRAMS:
        (tmp_path / program).write_text("#!/bin/sh\n")
        (tmp_path / program).chmod(0o755)
    monkeypatch.setenv("PATH", "/nonexistent")
    monkeypatch.setattr(latex, "TEX_DIRECTORIES", (str(tmp_path),))
    assert latex.find_tex() is True
    assert shutil.which("latex") == str(tmp_path / "latex")


def test_tex_is_not_found_when_a_program_is_missing(monkeypatch, tmp_path):
    (tmp_path / "latex").write_text("#!/bin/sh\n")
    (tmp_path / "latex").chmod(0o755)
    monkeypatch.setenv("PATH", "/nonexistent")
    monkeypatch.setattr(latex, "TEX_DIRECTORIES", (str(tmp_path),))
    assert latex.find_tex() is False


def test_the_fallback_draws_a_chart_with_the_author_math_and_warns(monkeypatch):
    monkeypatch.setattr(latex, "find_tex", lambda: False)
    pw.use(latex=True)
    with pytest.warns(UserWarning, match="Computer Modern mathtext"):
        figure = pw.line(FRAME, "hour", "net_load", backend="matplotlib", title=r"Forecast $\hat{y}_{t+h}$")
    assert figure.axes[0].get_title(loc="left") == r"Forecast $\hat{y}_{t+h}$"


@pytest.mark.parametrize("engine", ["letsplot", "plotnine"])
def test_an_engine_that_cannot_set_latex_refuses_it_and_names_the_way_out(engine):
    pw.use(latex=True)
    with pytest.raises(UnsupportedFeatureError, match="backend='matplotlib'"):
        pw.line(FRAME, "hour", "net_load", backend=engine)


def test_every_engine_still_draws_when_latex_is_off():
    for engine in ("letsplot", "plotnine", "matplotlib"):
        pw.line(FRAME, "hour", "net_load", backend=engine)


def test_escaping_a_figure_escapes_its_text_and_its_tick_names(monkeypatch):
    names = pd.DataFrame({"model": ["net_load", "peak_50%"], "score": [1.0, 2.0]})
    figure = pw.bar(names, "model", "score", backend="matplotlib", ylabel="R&D")
    latex.escape_figure(figure)
    axes = figure.axes[0]
    axes.figure.canvas.draw()
    assert axes.get_ylabel() == r"R\&D"
    assert [label.get_text() for label in axes.get_xticklabels()] == [r"Net\_load", r"Peak\_50\%"]


def test_a_latex_figure_draws_and_saves_with_the_parameters_that_made_it(tmp_path):
    import matplotlib as mpl
    from matplotlib.artist import Artist

    seen = []

    class Probe(Artist):
        def draw(self, renderer):
            seen.append(mpl.rcParams["font.size"])

    figure = latex.latex_figure_class()(figsize=(2, 2), parameters={"font.size": 31.0})
    figure.add_artist(Probe())
    figure.savefig(tmp_path / "probe.png")
    assert seen and set(seen) == {31.0}
    assert mpl.rcParams["font.size"] != 31.0
    assert type(figure).__module__ == "matplotlib.figure"


@pytest.mark.latex
@pytest.mark.skipif(not latex.find_tex(), reason="latex, dvipng and ghostscript are not installed")
def test_real_latex_sets_the_figure_and_exports_png_pdf_and_pgf(tmp_path):
    pw.use(latex=True)
    figure = pw.line(
        FRAME, "hour", "net_load", backend="matplotlib", title=r"Forecast $\hat{y}_{t+h}$ of net_load at 50%"
    )
    for name in ("figure.png", "figure.pdf", "figure.pgf"):
        pw.save(figure, tmp_path / name)
    assert (tmp_path / "figure.png").stat().st_size > 5_000
    assert b"/FontFile" in (tmp_path / "figure.pdf").read_bytes() or b"Type1" in (tmp_path / "figure.pdf").read_bytes()
    pgf = (tmp_path / "figure.pgf").read_text(encoding="utf-8")
    assert r"\hat{y}" in pgf and r"net\_load" in pgf and r"50\%" in pgf
