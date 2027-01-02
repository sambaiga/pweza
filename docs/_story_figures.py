"""The figures of the storytelling guide: one series of weekly errors told first without and then with a message."""

import numpy as np
import pandas as pd

import pweza as pw

RECONFIGURATION_WEEK = 30
RETRAINED_WEEK = 36


def weekly_errors() -> pd.DataFrame:
    """The weekly NRMSE of four simulated day-ahead forecasters of one feeder over a year.

    A reconfiguration of the feeder in week 30 raises the error of every method that knows only the old topology.
    The retrained model is refitted in week 36 and returns to its earlier level, the others do not.

    Returns:
        One row per week and method, with ``week``, ``method`` and ``nrmse`` in percent.
    """
    generator = np.random.default_rng(11)
    weeks = np.arange(1, 53)
    levels = {"Fixed model": 6.0, "Retrained model": 6.0, "Seasonal naive": 9.0, "Persistence": 12.0}
    frames = []
    for method, level in levels.items():
        error = level + generator.normal(0, 0.35, weeks.size)
        after = weeks >= RECONFIGURATION_WEEK
        error = error + np.where(after, 0.5 * level, 0.0)
        if method == "Retrained model":
            error = np.where(weeks >= RETRAINED_WEEK, level + generator.normal(0, 0.35, weeks.size), error)
        frames.append(pd.DataFrame({"week": weeks, "method": method, "nrmse": error}))
    return pd.concat(frames, ignore_index=True)


def story_figures() -> dict[str, object]:
    """The figures of the storytelling guide.

    Returns:
        Figure name to figure.
    """
    frame = weekly_errors()
    return {
        "story-cluttered": pw.line(frame, "week", "nrmse", by="method", xlabel="Week", ylabel="NRMSE, %", size="half"),
        "story-focused": pw.line(
            frame,
            "week",
            "nrmse",
            by="method",
            subject="Retrained model",
            label_ends=True,
            legend=False,
            spans=[(RECONFIGURATION_WEEK, RETRAINED_WEEK)],
            notes=[(RECONFIGURATION_WEEK + 0.5, 4.2, "Feeder reconfigured")],
            from_zero=True,
            title="Retraining brought the error back to its level before the change",
            subtitle="Weekly NRMSE of four day-ahead forecasters of one simulated feeder",
            xlabel="Week",
            ylabel="NRMSE, %",
            size="column",
        ),
    }
