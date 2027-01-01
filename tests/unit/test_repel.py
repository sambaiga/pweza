"""Tests of moving the labels of a figure apart."""

from matplotlib.backends.backend_agg import FigureCanvasAgg
import matplotlib.figure
import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.errors import UnsupportedFeatureError
from pweza.repel import repel

pytestmark = pytest.mark.unit


def crowded() -> matplotlib.figure.Figure:
    frame = pd.DataFrame(
        {
            "x": [1.0, 1.02, 1.04, 3.0],
            "y": [1.0, 1.01, 1.02, 2.0],
            "name": ["alpha", "beta", "gamma", "delta"],
        }
    )
    figure = pw.scatter(frame, "x", "y", by="name", backend="matplotlib")
    assert isinstance(figure, matplotlib.figure.Figure)
    FigureCanvasAgg(figure)
    return figure


def overlaps(figure: matplotlib.figure.Figure) -> int:
    canvas = FigureCanvasAgg(figure)
    canvas.draw()
    renderer = canvas.get_renderer()
    boxes = [text.get_window_extent(renderer) for text in figure.axes[0].texts]
    return sum(first.overlaps(second) for index, first in enumerate(boxes) for second in boxes[index + 1 :])


def test_labels_that_overlap_are_moved_apart():
    figure = crowded()
    before = overlaps(figure)
    assert before > 0
    assert overlaps(repel(figure)) < before


def test_the_figure_is_returned_and_keeps_its_labels():
    figure = crowded()
    names = sorted(text.get_text() for text in figure.axes[0].texts)
    assert repel(figure) is figure
    assert sorted(text.get_text() for text in figure.axes[0].texts if text.get_text()) == names


def test_a_figure_of_another_engine_is_refused_with_the_fix():
    with pytest.raises(UnsupportedFeatureError, match="backend='matplotlib'"):
        repel(object())


def test_a_missing_adjusttext_names_the_extra(monkeypatch):
    import builtins

    real = builtins.__import__

    def refuse(name, *args, **kwargs):
        if name == "adjustText":
            raise ImportError(name)
        return real(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", refuse)
    with pytest.raises(ImportError, match=r"pweza\[labels\]"):
        repel(np)
