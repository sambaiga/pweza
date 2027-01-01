"""Shared fixtures: small frames for every chart, and the engines each test runs on."""

import numpy as np
import pandas as pd
import pytest

BACKENDS = ["letsplot", "plotnine", "matplotlib"]


@pytest.fixture(params=BACKENDS)
def backend(request):
    return request.param


@pytest.fixture
def day() -> pd.DataFrame:
    hours = np.arange(24)
    load = 5 + 2 * np.sin(hours / 24 * 2 * np.pi)
    return pd.DataFrame(
        {
            "hour": np.tile(hours, 2),
            "load": np.concatenate([load, load + 0.3]),
            "lower": np.concatenate([load - 1, load - 0.7]),
            "upper": np.concatenate([load + 1, load + 1.3]),
            "series": ["observed"] * 24 + ["forecast"] * 24,
        }
    )


@pytest.fixture
def scores() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "model": ["persistence", "linear", "neural"] * 2,
            "feeder": ["a"] * 3 + ["b"] * 3,
            "nrmse": [0.30, 0.22, 0.18, 0.35, 0.26, 0.21],
        }
    )


@pytest.fixture
def skill() -> pd.DataFrame:
    rows = [
        (model, horizon, value)
        for model, values in {"linear": [0.05, 0.1, 0.2], "neural": [0.1, 0.2, 0.3]}.items()
        for horizon, value in zip(["1 h", "6 h", "24 h"], values, strict=True)
    ]
    return pd.DataFrame(rows, columns=["model", "horizon", "skill"])


@pytest.fixture
def feeders() -> pd.DataFrame:
    return pd.DataFrame({"feeder": ["a", "b", "c"], "persistence": [3.0, 4.0, 2.5], "twiga": [2.0, 3.1, 2.4]})


@pytest.fixture
def folds() -> pd.DataFrame:
    rng = np.random.default_rng(0)
    return pd.DataFrame(
        {
            "model": np.repeat(["persistence", "neural"], 8),
            "error": np.concatenate([rng.normal(0.3, 0.03, 8), rng.normal(0.2, 0.02, 8)]),
        }
    )


@pytest.fixture
def snapshot(request):
    """Compare data with the JSON file stored for a test, or write the file when ``PWEZA_UPDATE_SNAPSHOTS`` is set.

    Floats are rounded to five places so that the files do not change with the last bit of a computation.
    """
    import json
    import os
    from pathlib import Path

    folder = Path(__file__).parent / "snapshots"

    def round_floats(value):
        if isinstance(value, float):
            return round(value, 5)
        if isinstance(value, dict):
            return {str(key): round_floats(item) for key, item in value.items()}
        if isinstance(value, list | tuple):
            return [round_floats(item) for item in value]
        return value

    def check(data) -> None:
        text = json.dumps(round_floats(data), sort_keys=True, indent=1, default=str) + "\n"
        path = folder / f"{request.node.name}.json"
        if os.environ.get("PWEZA_UPDATE_SNAPSHOTS"):
            folder.mkdir(exist_ok=True)
            path.write_text(text, encoding="utf-8")
            return
        assert path.exists(), f"no snapshot {path.name}; run with PWEZA_UPDATE_SNAPSHOTS=1 to write it"
        assert text == path.read_text(encoding="utf-8"), f"{path.name} differs; review the change and update it"

    return check
