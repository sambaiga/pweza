"""Tests of the panel sizes and new panels."""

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


def test_a_golden_panel_and_a_share_of_the_text_width():
    assert tk.golden_height(10.0) == pytest.approx(6.18)
    assert tk.panel_size(0.5, 0.5, text_width=6.0) == (3.0, 1.5)
    width, height = tk.panel_size()
    assert height == pytest.approx(width * 0.618)


def test_a_new_panel_has_the_size_of_its_share_of_the_text_width():
    figure, axes = tk.new_panel(0.5, 0.5, text_width=6.0)
    assert tuple(figure.get_size_inches()) == (3.0, 1.5) and axes in figure.axes
