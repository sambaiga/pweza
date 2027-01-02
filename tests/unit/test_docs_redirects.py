"""Pages that moved leave a redirect at their old address, and the new address exists."""

from pathlib import Path
import sys

DOCS = Path(__file__).resolve().parents[2] / "docs"
sys.path.insert(0, str(DOCS))

from _redirects import MOVED, write_redirects  # noqa: E402


def test_every_moved_page_has_a_source_at_its_new_address():
    for new in MOVED.values():
        assert (DOCS / new).with_suffix(".md").exists(), new


def test_the_old_folder_holds_no_page_any_more():
    assert not list((DOCS / "examples").glob("*.md"))


def test_a_stub_is_written_for_every_old_address_and_points_at_the_new_one(tmp_path):
    written = write_redirects(tmp_path)
    assert sorted(written) == sorted(MOVED)
    stub = (tmp_path / "examples" / "bars.html").read_text()
    assert "../charts/bars.html" in stub
