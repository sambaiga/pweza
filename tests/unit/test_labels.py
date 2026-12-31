"""Tests of the label capitalisation."""

import pytest

from pweza.labels import capital, hyphenated

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("hour of day", "Hour of day"),
        ("k", "K"),
        ("", ""),
        ("t-SNE", "t-SNE"),
        ("fANOVA", "fANOVA"),
        ("t-test", "T-test"),
        (3, 3),
        (None, None),
    ],
)
def test_capital_changes_only_plain_lower_case_text(given, expected):
    assert capital(given) == expected


def test_hyphenated_needs_a_hyphen_and_a_capital():
    assert hyphenated("t-SNE") and not hyphenated("t-test") and not hyphenated("ab")
