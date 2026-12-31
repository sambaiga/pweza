"""Tests of styles and of the use/using state: isolation, restoring and the documented errors."""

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
    assert pw.current_style().name == "book"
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
    assert pw.current_style().name == "book"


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
    pw.use("book", backend="plotnine")
    with pytest.raises(RuntimeError), pw.using("pweza", backend="matplotlib"):
        assert (pw.current_style().name, pw.current_backend()) == ("pweza", "matplotlib")
        raise RuntimeError("boom")
    assert (pw.current_style().name, pw.current_backend()) == ("book", "plotnine")


def test_using_without_arguments_changes_nothing():
    pw.use("pweza", backend="plotnine")
    with pw.using():
        assert (pw.current_style().name, pw.current_backend()) == ("pweza", "plotnine")


def test_an_unknown_preset_lists_the_valid_ones():
    with pytest.raises(UnknownChoiceError, match="choose one of book, pweza"):
        pw.preset("neon")


def test_modified_returns_a_copy_and_leaves_the_preset_alone():
    larger = pw.preset("book").modified(base_size=14)
    assert (larger.base_size, pw.preset("book").base_size) == (14, 10.0)


@pytest.mark.parametrize("field", ["base_size", "title_size", "line_width", "point_size"])
def test_a_non_positive_size_is_rejected(field):
    with pytest.raises(ValueError, match=f"{field} must be positive"):
        pw.preset("book").modified(**{field: 0})


def test_a_style_object_can_be_used_directly():
    pw.use(pw.preset("book").modified(grid=True))
    assert pw.current_style().grid is True


def test_modified_rejects_a_name_that_is_not_a_field():
    with pytest.raises(TypeError):
        pw.preset("book").modified(colour="red")


def test_a_style_names_the_line_weights_of_the_book_and_rejects_a_non_positive_one():
    assert (pw.preset("book").subject_width, pw.preset("book").second_width, pw.preset("book").context_width) == (
        1.7,
        0.85,
        0.5,
    )
    book = pw.preset("book")
    assert book.subject_width > book.second_width > book.context_width
    with pytest.raises(ValueError, match="second_width"):
        pw.preset("book").modified(second_width=0)
