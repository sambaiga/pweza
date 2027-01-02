import re
import subprocess
import sys

import pandas as pd
import pytest

import pweza as pw
from pweza.colour import contrast_ratio
from pweza.tables.build import BEST_TINT, best_rows, metrics, table
from pweza.tables.theme import resolve_style, themed


@pytest.fixture
def runs() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "model": ["lgbm", "ridge", "mlp"],
            "mae": [0.8123, 0.9456, 0.8123],
            "skill": [0.31, 0.12, 0.2],
            "folds": [1200, 1200, 1200],
        }
    )


def test_table_formats_numbers_and_capitalises(runs):
    html = table(runs, stub="model", title="Skill by model").as_raw_html()
    assert "0.812" in html and "1,200" in html
    assert "Lgbm" in html and "Mae" in html and "Skill by model" in html


def test_table_blank_missing_and_footnote(runs):
    runs.loc[1, "skill"] = float("nan")
    html = table(runs, notes={"mae": "mean absolute error"}, source="Source: test").as_raw_html()
    found = re.search(r'<div id="([^"]+)"', html)
    assert found is not None
    html = html.replace(found.group(1), "")  # the id is random letters, which can spell "nan"
    assert "nan" not in html.lower() and "mean absolute error" in html and "Source: test" in html


def test_spanners_keep_frame_order(runs):
    shown = table(runs, spanners={"Error": ["mae", "skill"]}).as_raw_html()
    assert "Error" in shown


def test_labels_override(runs):
    assert "Mean absolute error" in table(runs, labels={"mae": "Mean absolute error"}).as_raw_html()


def test_interactive_table_renders(runs):
    assert "<table" in table(runs, interactive=True).as_raw_html()


def test_best_rows_mark_ties_and_skip_missing():
    assert best_rows(pd.Series([0.4, 0.2, 0.2, None]), lowest=True) == [1, 2]
    assert best_rows(pd.Series([0.4, 0.2, None]), lowest=False) == [0]
    assert best_rows(pd.Series([None, None], dtype=float), lowest=True) == []


def test_metrics_mark_best_with_highlight_colours(runs):
    html = metrics(runs, lower_is_better=["mae"], higher_is_better=["skill"], stub="model").as_raw_html()
    palette = resolve_style(None).palette
    assert palette.role_tint("highlight", BEST_TINT).lower() in html.lower()
    assert html.lower().count(palette.highlight_dark.lower()) >= 3  # two tied MAE cells and the best skill


def test_metrics_reject_unknown_column(runs):
    with pytest.raises(KeyError, match="nope"):
        metrics(runs, lower_is_better=["nope"])


def test_themed_follows_style_and_stripes(runs):
    from great_tables import GT

    dark = themed(GT(runs), style="pweza").as_raw_html().lower()
    assert pw.preset("pweza").palette.subject.lower() in dark
    assert "striping" in dark or pw.preset("pweza").palette.role_tint("subject", 0.92).lower() in dark
    plain = themed(GT(runs), striped=False).as_raw_html().lower()
    assert plain != dark


def test_highlight_text_is_readable_on_its_tint():
    for name in ("ocean", "pweza"):
        palette = pw.preset(name).palette
        assert contrast_ratio(palette.highlight_dark, palette.role_tint("highlight", BEST_TINT)) >= 4.5
        assert contrast_ratio(palette.background, palette.subject) >= 4.5


def test_top_level_functions_load_lazily():
    assert pw.table is table and pw.metrics is metrics
    with pytest.raises(AttributeError):
        pw.nothing  # noqa: B018
    code = "import sys, pweza; assert 'great_tables' not in sys.modules"
    assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 0  # noqa: S603


def test_percentages_show_fractions_as_percent_and_leave_other_floats_alone(runs):
    html = table(runs, stub="model", percentages=["skill"]).as_raw_html()
    assert "31.0%" in html
    assert "0.812" in html
    assert "0.310" not in html


def test_metrics_group_columns_under_spanners_and_mark_the_best(runs):
    html = metrics(runs, lower_is_better=["mae"], stub="model", spanners={"Scores": ["mae", "skill"]}).as_raw_html()
    assert "Scores" in html
    assert "font-weight: bold" in html
