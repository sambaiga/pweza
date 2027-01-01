"""Tests of the sketch of the lanes of inputs."""

import matplotlib.figure
import numpy as np
import pytest

import pweza as pw
from pweza.diagrams import Input
from pweza.diagrams.inputs import wave

pytestmark = pytest.mark.unit

LANES = [
    Input("History", "load", "graph-up", after_note="Unknown at the origin"),
    Input("Calendar", "known", "calendar3", after="seen"),
    Input("Weather", "forecast", "cloud-sun", before="none", after="forecast", after_note="Issued"),
]


def drawn() -> matplotlib.figure.Figure:
    figure = pw.information(LANES, width=6.0)
    assert isinstance(figure, matplotlib.figure.Figure)
    return figure


def test_each_lane_wave_stays_within_one_and_differs_from_the_others():
    position = np.linspace(0, 1, 100)
    waves = [wave(index, position) for index in range(4)]
    assert all(np.abs(values).max() <= 1.0 + 1e-9 for values in waves)
    assert not np.allclose(waves[1], waves[2])


def test_the_sketch_names_the_window_the_horizon_and_the_origin():
    texts = {text.get_text() for text in drawn().axes[0].texts}
    assert {"Look-back window $W$", "Horizon $H$", "Origin $t$", "Time"} <= texts


def test_a_lane_without_values_before_the_origin_has_no_panel_there():
    figure = drawn()
    panels = figure.axes[0].collections
    assert len(panels) == 5  # two before, three after


def test_each_lane_writes_its_note_after_the_origin():
    texts = {text.get_text() for text in drawn().axes[0].texts}
    assert {"Unknown at the origin", "Issued"} <= texts
