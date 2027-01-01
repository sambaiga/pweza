"""Tests of the greyscale and colour-vision preview of a figure."""

import pandas as pd
import pytest

import pweza as pw
from pweza.choices import VISIONS
from pweza.errors import UnknownChoiceError
from pweza.preview import preview

pytestmark = pytest.mark.unit

FRAME = pd.DataFrame({"model": list("abab"), "group": ["x", "x", "y", "y"], "value": [3.0, 2.0, 2.0, 3.0]})


def test_a_file_is_written_for_each_view(tmp_path):
    figure = pw.bar(FRAME, "model", "value", by="group", backend="matplotlib")
    written = preview(figure, tmp_path / "load.png")
    assert set(written) == set(VISIONS)
    assert all(file.exists() and file.name.startswith("load-") for file in written.values())


def test_the_greyscale_file_has_no_colour(tmp_path):
    import numpy as np
    from PIL import Image

    figure = pw.bar(FRAME, "model", "value", by="group", backend="matplotlib")
    written = preview(figure, tmp_path / "load.png", visions=["greyscale"])
    with Image.open(written["greyscale"]) as image:
        pixels = np.asarray(image.convert("RGBA"))
    assert (pixels[..., 0] == pixels[..., 1]).all() and (pixels[..., 1] == pixels[..., 2]).all()


def test_an_unknown_view_is_refused_before_anything_is_drawn(tmp_path):
    figure = pw.bar(FRAME[FRAME["group"] == "x"], "model", "value", backend="matplotlib")
    with pytest.raises(UnknownChoiceError, match="greyscale"):
        preview(figure, tmp_path / "load.png", visions=["blind"])
    assert not list(tmp_path.iterdir())
