import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.errors import MissingColumnError


def curves() -> pd.DataFrame:
    level = np.linspace(0.1, 0.9, 5)
    return pd.concat(
        [
            pd.DataFrame({"forecast": level, "observed": level, "model": "calibrated"}),
            pd.DataFrame({"forecast": level, "observed": level * 0.8, "model": "overconfident"}),
        ]
    )


def test_both_axes_run_from_zero_to_one_and_the_diagonal_is_drawn_first():
    figure = pw.reliability(curves(), "forecast", "observed", by="model", backend="matplotlib")
    axes = figure.axes[0]
    assert axes.get_xlim() == (0.0, 1.0) and axes.get_ylim() == (0.0, 1.0)
    assert list(axes.lines[0].get_xdata()) == [0, 1] and list(axes.lines[0].get_ydata()) == [0, 1]
    assert len(axes.lines) == 3  # the diagonal and one line for each model


def test_each_curve_is_named_at_its_end_and_there_is_no_legend():
    figure = pw.reliability(curves(), "forecast", "observed", by="model", backend="matplotlib")
    assert [text.get_text() for text in figure.axes[0].texts] == ["Calibrated", "Overconfident"]
    assert figure.axes[0].get_legend() is None


def test_a_curve_is_drawn_in_order_of_forecast_even_if_the_rows_are_not():
    shuffled = curves().sample(frac=1.0, random_state=1)
    figure = pw.reliability(shuffled, "forecast", "observed", by="model", backend="matplotlib")
    for line in figure.axes[0].lines[1:]:
        assert np.all(np.diff(line.get_xdata()) > 0)


def test_a_probability_outside_zero_to_one_and_a_missing_column_are_refused():
    with pytest.raises(ValueError, match="between 0 and 1"):
        pw.reliability(curves().assign(observed=1.5), "forecast", "observed", backend="matplotlib")
    with pytest.raises(MissingColumnError):
        pw.reliability(curves(), "forecast", "nothing", backend="matplotlib")


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_it_draws_on_every_engine_with_and_without_groups(backend, tmp_path):
    single = curves()[curves()["model"] == "calibrated"]
    for number, frame, by in ((0, curves(), "model"), (1, single, None)):
        figure = pw.reliability(frame, "forecast", "observed", by=by, size="phone", backend=backend)
        assert pw.save(figure, tmp_path / f"{number}.png").stat().st_size > 1000
