"""Tests of the two halos of a lets-plot direct label: the box that exports everywhere and the native outline."""

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.errors import UnknownChoiceError, UnsupportedFeatureError
from pweza.settings import current_halo, reset, using

pytestmark = pytest.mark.unit

FRAME = pd.DataFrame(
    {
        "hour": np.tile(np.arange(10), 2),
        "load": np.r_[np.arange(10.0), np.arange(10.0) * 0.5],
        "series": ["Observed"] * 10 + ["Model"] * 10,
    }
)


def labelled():
    return pw.line(FRAME, "hour", "load", by="series", label_ends=True, legend=False, backend="letsplot")


def layer_kinds(figure) -> list[str]:
    return [layer["geom"] for layer in figure.as_dict()["layers"]]


def test_the_box_halo_is_the_default():
    reset()
    assert current_halo() == "box"
    assert "label" in layer_kinds(labelled())


def test_the_native_halo_draws_the_outline_in_the_text_layer():
    with using(halo="native"):
        figure = labelled()
    text = [layer for layer in figure.as_dict()["layers"] if layer["geom"] == "text"]
    assert text and all(layer["halo_width"] > 0 for layer in text)
    assert "label" not in layer_kinds(figure)


def test_the_halo_is_restored_after_a_block():
    with using(halo="native"):
        assert current_halo() == "native"
    assert current_halo() == "box"


def test_use_sets_and_reset_clears_the_halo():
    pw.use(halo="native")
    assert current_halo() == "native"
    reset()
    assert current_halo() == "box"


def test_an_unknown_halo_is_refused():
    with pytest.raises(UnknownChoiceError, match="box, native"):
        pw.use(halo="glow")


def test_the_native_halo_is_saved_as_svg(tmp_path):
    with using(halo="native"):
        path = pw.save(labelled(), tmp_path / "load.svg", lint=False)
    assert "stroke-linejoin:round" in path.read_text(encoding="utf-8")


def test_the_native_halo_cannot_be_saved_as_png_and_the_error_says_so(tmp_path):
    with using(halo="native"), pytest.raises(UnsupportedFeatureError, match="SVG"):
        pw.save(labelled(), tmp_path / "load.png", lint=False)
