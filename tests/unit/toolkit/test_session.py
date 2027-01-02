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


def test_a_session_style_takes_latex_from_the_setting_unless_told():
    from pweza.toolkit.session import session_parameters

    assert "text.usetex" not in session_parameters(None, False)
    assert session_parameters(None, True).get("mathtext.fontset") == "cm" or session_parameters(None, True).get(
        "text.usetex"
    )
    pw.use(latex=True)
    assert session_parameters(None, None) == session_parameters(None, True)
