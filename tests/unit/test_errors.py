"""Tests of the error classes: the messages tell the user what to do, and the bases allow broad catches."""

import pytest

from pweza.errors import EngineNotInstalledError, PwezaError, UnknownChoiceError, UnsupportedFeatureError

pytestmark = pytest.mark.unit


def test_a_missing_engine_names_the_install_command():
    error = EngineNotInstalledError("plotnine", "plotnine")
    assert "pip install 'pweza[plotnine]'" in str(error)
    assert (error.backend, error.extra) == ("plotnine", "plotnine")


def test_an_unknown_choice_lists_the_valid_names():
    error = UnknownChoiceError("backend", "bokeh", ("letsplot", "plotnine"))
    assert str(error) == "unknown backend 'bokeh'; choose one of letsplot, plotnine"


@pytest.mark.parametrize(
    ("error", "builtin"),
    [
        (UnknownChoiceError("size", "x", ("a",)), ValueError),
        (EngineNotInstalledError("plotnine", "plotnine"), ImportError),
        (UnsupportedFeatureError("no ridges"), NotImplementedError),
    ],
)
def test_every_error_is_a_pweza_error_and_a_builtin(error, builtin):
    assert isinstance(error, PwezaError)
    assert isinstance(error, builtin)
