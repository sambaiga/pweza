"""Tests of the use and using state: isolation, restoring and the documented errors."""

import pytest

import pweza as pw
from pweza.errors import UnknownChoiceError
from pweza.settings import ENVIRONMENT_VARIABLE

pytestmark = pytest.mark.unit


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    monkeypatch.delenv(ENVIRONMENT_VARIABLE, raising=False)
    pw.reset()
    yield
    pw.reset()


def test_the_defaults_are_the_book_style_and_lets_plot():
    assert pw.current_style().name == "ocean"
    assert pw.current_backend() == "letsplot"


def test_use_sets_the_style_and_the_engine():
    pw.use("pweza", backend="plotnine")
    assert (pw.current_style().name, pw.current_backend()) == ("pweza", "plotnine")


def test_use_with_only_a_backend_keeps_the_style():
    pw.use("pweza")
    pw.use(backend="matplotlib")
    assert (pw.current_style().name, pw.current_backend()) == ("pweza", "matplotlib")


def test_a_failed_use_changes_nothing():
    with pytest.raises(UnknownChoiceError, match="unknown backend 'bokeh'"):
        pw.use("pweza", backend="bokeh")
    assert pw.current_style().name == "ocean"


def test_the_environment_variable_selects_the_engine_and_use_overrides_it(monkeypatch):
    monkeypatch.setenv(ENVIRONMENT_VARIABLE, "plotnine")
    assert pw.current_backend() == "plotnine"
    pw.use(backend="matplotlib")
    assert pw.current_backend() == "matplotlib"


def test_a_bad_environment_variable_is_reported(monkeypatch):
    monkeypatch.setenv(ENVIRONMENT_VARIABLE, "bokeh")
    with pytest.raises(UnknownChoiceError, match="choose one of letsplot, plotnine, matplotlib"):
        pw.current_backend()


def test_using_restores_the_previous_settings_even_after_an_error():
    pw.use("ocean", backend="plotnine")
    with pytest.raises(RuntimeError), pw.using("pweza", backend="matplotlib"):
        assert (pw.current_style().name, pw.current_backend()) == ("pweza", "matplotlib")
        raise RuntimeError("boom")
    assert (pw.current_style().name, pw.current_backend()) == ("ocean", "plotnine")


def test_using_without_arguments_changes_nothing():
    pw.use("pweza", backend="plotnine")
    with pw.using():
        assert (pw.current_style().name, pw.current_backend()) == ("pweza", "plotnine")


def test_a_style_object_can_be_used_directly():
    pw.use(pw.preset("ocean").modified(grid=True))
    assert pw.current_style().grid is True


def test_latex_is_off_by_default_and_use_using_and_reset_change_it():
    from pweza.settings import current_latex

    assert current_latex() is False
    pw.use(latex=True)
    assert current_latex() is True
    pw.use(backend="matplotlib")
    assert current_latex() is True
    with pw.using(latex=False):
        assert current_latex() is False
    assert current_latex() is True
    with pw.using(backend="plotnine"):
        assert current_latex() is True
    pw.reset()
    assert current_latex() is False
