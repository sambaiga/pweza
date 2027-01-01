"""Tests of the provenance written into a saved figure."""

import pandas as pd
import pytest

import pweza as pw
from pweza.provenance import embed, read, record

pytestmark = pytest.mark.unit

FRAME = pd.DataFrame({"hour": range(5), "load": range(5)})


@pytest.mark.parametrize("suffix", ["png", "svg"])
def test_the_entries_of_the_author_are_read_back(tmp_path, suffix):
    figure = pw.line(FRAME, "hour", "load", backend="matplotlib")
    path = pw.save(figure, tmp_path / f"load.{suffix}", provenance={"data": "feeder.csv", "commit": "abc123"})
    entries = read(path)
    assert entries["data"] == "feeder.csv" and entries["commit"] == "abc123"
    assert entries["engine"] == "matplotlib" and entries["pweza"]


def test_a_saved_png_is_still_a_valid_image(tmp_path):
    from PIL import Image

    path = pw.save(pw.line(FRAME, "hour", "load", backend="matplotlib"), tmp_path / "load.png", provenance=True)
    with Image.open(path) as image:
        image.load()


def test_a_figure_saved_without_provenance_carries_none(tmp_path):
    path = pw.save(pw.line(FRAME, "hour", "load", backend="matplotlib"), tmp_path / "load.png")
    assert read(path) == {}


def test_no_time_is_written_so_the_same_figure_gives_the_same_entries():
    figure = pw.line(FRAME, "hour", "load", backend="matplotlib")
    assert record(figure, {"data": "a"}) == record(figure, {"data": "a"})


def test_text_outside_ascii_survives_the_round_trip(tmp_path):
    path = pw.save(
        pw.line(FRAME, "hour", "load", backend="matplotlib"),
        tmp_path / "load.svg",
        provenance={"note": "Kigoma & Ifakara <ok>"},
    )
    assert read(path)["note"] == "Kigoma & Ifakara <ok>"


def test_other_file_types_are_refused(tmp_path):
    figure = pw.line(FRAME, "hour", "load", backend="matplotlib")
    with pytest.raises(ValueError, match=r"\.png and \.svg"):
        pw.save(figure, tmp_path / "load.pdf", provenance=True)
    with pytest.raises(ValueError, match=r"\.png and \.svg"):
        read(tmp_path / "load.pdf")


def test_a_damaged_png_is_refused(tmp_path):
    broken = tmp_path / "broken.png"
    broken.write_bytes(b"not a picture")
    with pytest.raises(ValueError, match="PNG"):
        embed(broken, {"a": "b"})
