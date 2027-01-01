"""Tests of the pweza command."""

import pytest

from pweza import cli
from pweza.style import PRESETS

pytestmark = pytest.mark.unit


def test_presets_lists_every_preset_with_its_subject_and_background(capsys):
    assert cli.main(["presets"]) == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert [line.split("\t")[0] for line in lines] == list(PRESETS)
    assert all(len(line.split("\t")) == 3 for line in lines)


def test_the_specimen_frame_is_three_simulated_days_of_24_hours():
    frame = cli.specimen_frame()
    assert frame.shape == (72, 3) and sorted(frame["day"].unique()) == ["Monday", "Sunday", "Tuesday"]
    assert frame["load"].between(0, 1.2).all()


def test_gallery_writes_one_svg_with_alternative_text_for_each_chosen_preset(tmp_path, capsys):
    assert cli.main(["gallery", str(tmp_path / "out"), "--style", "night", "--style", "journal"]) == 0
    written = sorted(path.name for path in (tmp_path / "out").iterdir())
    assert written == ["journal.svg", "night.svg"]
    assert "<desc" in (tmp_path / "out" / "night.svg").read_text()
    assert capsys.readouterr().out.count(".svg") == 2


def test_the_gallery_passes_the_check_it_is_a_model_for(tmp_path):
    cli.main(["gallery", str(tmp_path), "--style", "ocean"])
    assert cli.main(["check", str(tmp_path)]) == 0


def test_check_fails_on_a_figure_without_alternative_text(tmp_path, capsys):
    (tmp_path / "bare.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"></svg>')
    assert cli.main(["check", str(tmp_path)]) == 1
    assert "bare.svg" in capsys.readouterr().out


def test_an_unknown_preset_or_command_is_refused():
    with pytest.raises(SystemExit):
        cli.main(["gallery", "out", "--style", "neon"])
    with pytest.raises(SystemExit):
        cli.main(["unknown"])
