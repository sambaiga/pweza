"""Tests of the checks on the data frame a chart is given."""

import pandas as pd
import pytest

from pweza.errors import MissingColumnError
from pweza.frames import check_columns

pytestmark = pytest.mark.unit

FRAME = pd.DataFrame({"hour": range(6), "load": range(6)})


def test_a_missing_column_is_named_with_its_role_and_the_columns_there_are():
    with pytest.raises(MissingColumnError, match="'nope'"):
        check_columns(FRAME, {"horizontal": "hour", "vertical": "nope"})


def test_a_role_without_a_column_is_skipped():
    check_columns(FRAME, {"horizontal": "hour", "by": None})


def test_the_summaries_check_their_columns_through_the_same_function():
    from pweza.summaries import rank_by_condition

    with pytest.raises(MissingColumnError, match="'score'"):
        rank_by_condition(FRAME.assign(model="a", metric="m"), "model", "metric", "score")
