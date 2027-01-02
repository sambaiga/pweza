"""Tests of the session style of matplotlib."""

import pytest

import pweza as pw
from pweza import toolkit as tk

pytestmark = pytest.mark.unit


@pytest.fixture(autouse=True)
def clean_state():
    pw.reset()
    tk.use_file_backend()
    yield
    pw.reset()


def test_configure_and_styled_set_the_matplotlib_defaults_to_the_style():
    import matplotlib as mpl

    before = mpl.rcParams["axes.spines.top"]
    with tk.styled("journal"):
        assert mpl.rcParams["axes.spines.top"] is False
        assert mpl.rcParams["axes.titlelocation"] == "left"
    assert mpl.rcParams["axes.spines.top"] == before
    try:
        tk.configure("pweza")
        assert mpl.rcParams["axes.titlelocation"] == "left"
    finally:
        mpl.rcdefaults()


def test_a_session_style_sets_the_text_in_latex_when_it_is_installed(monkeypatch):
    from pweza.engines import latex
    from pweza.toolkit.session import session_parameters

    monkeypatch.setattr(latex, "find_tex", lambda: True)
    assert "text.usetex" not in session_parameters(None, False)
    assert session_parameters(None, True)["text.usetex"] is True


def test_a_session_style_falls_back_to_mathtext_with_one_warning_when_it_is_not(monkeypatch):
    from pweza.engines import latex
    from pweza.toolkit.session import session_parameters

    monkeypatch.setattr(latex, "find_tex", lambda: False)
    latex.warned.clear()
    with pytest.warns(UserWarning, match="Computer Modern mathtext"):
        parameters = session_parameters(None, True)
    assert parameters["mathtext.fontset"] == "cm" and "text.usetex" not in parameters
    latex.warned.clear()


def test_a_session_style_follows_the_latex_setting_unless_told(monkeypatch):
    from pweza.engines import latex
    from pweza.toolkit.session import session_parameters

    monkeypatch.setattr(latex, "find_tex", lambda: True)
    pw.use(latex=True)
    assert session_parameters(None, None) == session_parameters(None, True)
    assert "text.usetex" not in session_parameters(None, False)
