"""Tests of the version string: the installed version, and the fallback for an uninstalled source tree."""

import importlib
from importlib.metadata import PackageNotFoundError
from unittest import mock

import pytest

import pweza

pytestmark = pytest.mark.unit


def test_the_version_is_a_non_empty_string():
    assert isinstance(pweza.__version__, str) and pweza.__version__


def test_an_uninstalled_source_tree_reports_an_unknown_version():
    with mock.patch("importlib.metadata.version", side_effect=PackageNotFoundError):
        reloaded = importlib.reload(pweza)
        assert reloaded.__version__ == "0+unknown"
    importlib.reload(pweza)
