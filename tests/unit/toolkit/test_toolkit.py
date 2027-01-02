"""Tests of the toolkit package: the lazy import and the documentation of every name."""

import subprocess
import sys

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


def test_importing_pweza_or_the_toolkit_does_not_import_matplotlib():
    code = "import sys, pweza; from pweza import toolkit; print('matplotlib' in sys.modules)"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)  # noqa: S603
    assert result.stdout.strip() == "False"


def test_the_toolkit_is_reached_as_an_attribute_of_pweza():
    assert pw.toolkit is tk


def test_every_function_of_the_toolkit_is_named_in_the_documentation():
    from pathlib import Path

    page = (Path(__file__).resolve().parents[3] / "docs" / "guide" / "toolkit.md").read_text(encoding="utf-8")
    assert [name for name in tk.__all__ if name not in page] == []
