"""Tests of the stylesheet tokens: they follow the palette and the committed stylesheet is current."""

from branding import write_css_tokens
import pytest

from pweza.palette import PWEZA

pytestmark = pytest.mark.unit


def test_the_tokens_hold_the_palette_roles_for_both_themes():
    block = write_css_tokens.render_tokens()
    assert f"--pw-primary: {PWEZA.subject};" in block
    assert f"--pw-highlight: {PWEZA.highlight};" in block
    assert block.count("html[data-theme=") == 1
    assert block.startswith(write_css_tokens.START) and block.endswith(write_css_tokens.END)


def test_replacing_the_block_keeps_the_text_around_it():
    text = f"before\n{write_css_tokens.START}\nold\n{write_css_tokens.END}\nafter"
    replaced = write_css_tokens.replace_block(text, "NEW")
    assert replaced == "before\nNEW\nafter"


def test_a_stylesheet_without_markers_is_refused():
    with pytest.raises(ValueError, match="needs the markers"):
        write_css_tokens.replace_block("body {}", "NEW")


@pytest.mark.integration
def test_the_committed_stylesheet_tokens_are_current():
    assert write_css_tokens.main(["--check"]) == 0


@pytest.mark.integration
def test_an_outdated_stylesheet_is_reported(tmp_path, monkeypatch, capsys):
    stale = tmp_path / "pweza.css"
    stale.write_text(f"{write_css_tokens.START}\n--pw-primary: red;\n{write_css_tokens.END}", encoding="utf-8")
    monkeypatch.setattr(write_css_tokens, "STYLESHEET", stale)
    assert write_css_tokens.main(["--check"]) == 1
    assert "out of date" in capsys.readouterr().out
    assert write_css_tokens.main([]) == 0
    assert write_css_tokens.main(["--check"]) == 0
