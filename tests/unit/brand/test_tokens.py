"""Tests that the generated brand module is well formed and has not drifted from the kinyonga brand file."""

import os
from pathlib import Path
import subprocess
import sys

import pytest
import sync_brand

from pweza.brand.tokens import TOKENS

pytestmark = pytest.mark.unit
ROOT = Path(__file__).resolve().parents[3]
BRAND = Path(os.environ.get("KINYONGA_BRAND", ROOT.parent / "kinyonga" / "brand" / "brand.yml"))


def test_every_token_is_an_upper_case_hex_colour():
    assert all(len(value) == 7 and value.startswith("#") and value == value.upper() for value in TOKENS.values())


@pytest.mark.skipif(not BRAND.exists(), reason="the kinyonga clone is not next to this repository")
def test_the_committed_tokens_match_the_brand_file():
    result = subprocess.run(  # noqa: S603
        [sys.executable, str(ROOT / "scripts" / "sync_brand.py"), "--check", "--brand", str(BRAND)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout


def test_a_missing_token_is_reported(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts"))

    brand = tmp_path / "brand.yml"
    brand.write_text("color:\n  palette:\n    ink: '#000000'\n", encoding="utf-8")
    with pytest.raises(KeyError, match="brand palette lacks"):
        sync_brand.read_tokens(brand)


def test_render_round_trips_the_tokens():
    sys.path.insert(0, str(ROOT / "scripts"))

    text = sync_brand.render({"ink": "#1E293B"})
    assert '"ink": "#1E293B"' in text and text.endswith("}\n")
