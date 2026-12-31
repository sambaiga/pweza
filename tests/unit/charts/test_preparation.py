"""Tests of what every chart checks before drawing: columns and axis titles."""

import pandas as pd
import pytest

import pweza as pw
from pweza.charts.preparation import check_columns, column_title, first_seen
from pweza.errors import MissingColumnError

pytestmark = pytest.mark.unit

FRAME = pd.DataFrame({"hour": range(6), "load": range(6)})


def test_a_title_longer_than_its_axis_is_warned_about():
    with pytest.warns(UserWarning, match="vertical axis title .* is longer than its axis"):
        pw.line(
            FRAME,
            "hour",
            "load",
            ylabel="Mean absolute error of the day-ahead net load forecast",
            size="half",
            backend="matplotlib",
        )


def test_a_concise_title_is_not_warned_about(recwarn):
    pw.line(FRAME, "hour", "load", backend="matplotlib")
    assert not [warning for warning in recwarn if issubclass(warning.category, UserWarning)]


def test_a_missing_column_is_named_with_its_role_and_the_columns_there_are():
    with pytest.raises(MissingColumnError, match="'nope'"):
        check_columns(FRAME, {"horizontal": "hour", "vertical": "nope"})


def test_a_role_without_a_column_is_skipped():
    check_columns(FRAME, {"horizontal": "hour", "by": None})


def test_a_column_name_becomes_an_axis_title_and_values_keep_their_first_order():
    assert column_title("net_load") == "Net load"
    assert first_seen(["b", "a", "b", 3]) == ["b", "a", "3"]
