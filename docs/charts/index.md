# Charts

Each chart answers one question about forecasts and their errors. Find the question below, open the page and copy
the example; every page shows the chart, the call that draws it and how to read it. The charts share one
[contract](../guide/charts.md): a frame, the names of its columns, and the same options for title, size, engine and
style.

| Question | Chart | Page |
|---|---|---|
| How does a series move over time, with its interval? | `pw.line`, `pw.fan` | [Time series](time-series.md) |
| How wide is the spread of a forecast, and where does it change? | `pw.fan` | [Time series](time-series.md) |
| Which method is better, and by how much? | `pw.bar`, `pw.change_bars`, `pw.dumbbell` | [Comparisons](comparisons.md) |
| Is a difference real or only noise? | `pw.forest`, `pw.significance` | [Comparisons](comparisons.md) |
| How does a score vary over two categories? | `pw.heatmap` | [Comparisons](comparisons.md) |
| How does a series depend on its own past? | `pw.acf` | [Time series](time-series.md) |
| Where is the best setting of two? | `pw.contour` | [Comparisons](comparisons.md) |
| Does the order of the models change with the window or the backtest? | `pw.rank_lines` | [Comparisons](comparisons.md) |
| How do groups differ in level, spread, shape and count? | `pw.strip`, `pw.bar`, `pw.intervals`, `summaries.mean_interval` | [Categorical data](categorical.md) |
| How are the errors of each group distributed? | `pw.density`, `pw.ridgeline`, `pw.strip`, `pw.histogram` | [Distributions](distributions.md) |
| Do two measures agree, and which points disagree? | `pw.scatter` | [Comparisons](comparisons.md) |
| Which forecast is worth more, and to which user? | `pw.value_curves` | [Comparisons](comparisons.md) |
| Are the intervals and probabilities calibrated? | `pw.coverage`, `pw.pit_ecdf`, `pw.reliability` | [Calibration](calibration.md) |
| Do wider intervals buy the coverage they cost? | `pw.coverage_width` | [Calibration](calibration.md) |
| How was the backtest built, and how do its scores reduce to a figure? | `pw.folds`, `pweza.summaries` | [Backtests](backtests.md) |

## By the kind of chart

The same pages are also organised by the function that draws each chart. Each page states the question a figure
answers, gives the call that draws it and says how to read it. The data are simulated for the documentation and have
the shape of real forecasting cases, so every example runs as written.

| Page | Functions | You will draw |
|---|---|---|
| [Lines, bands and fans](lines.md) | `pw.line`, `pw.fan`, `pw.value_curves`, `pw.coverage` | the forecast of a day and its spread, many quantile levels on one axis, survival, value against a cost ratio, expected loss, skill by days ahead, coverage by days ahead |
| [Bars, dumbbells and effects](bars.md) | `pw.bar`, `pw.change_bars`, `pw.dumbbell`, `pw.forest`, `pw.significance` | methods against a reference, pairs of methods that differ, best and worst days, scores rescaled across datasets, effects with intervals |
| [Densities, ridgelines and histograms](densities.md) | `pw.density`, `pw.ridgeline`, `pw.histogram`, `pw.strip`, `pw.pit_ecdf` | a distribution on two kinds of day, the error across levels, p-values against their expected level, onsets by zone, PIT values |
| [Matrices, scatters and folds](matrices-and-scatters.md) | `pw.heatmap`, `pw.scatter`, `pw.folds` | the folds of a backtest, coverage on every fold, a signal against an index |
| [Reliability and width](reliability.md) | `pw.reliability`, `pw.coverage_width` | observed frequency against the stated probability, coverage against the width of an interval |
| [Sizes and presets](../guide/sizes-and-presets.md) | `pw.save`, `size=`, `style=` | the same charts at the size of a slide, on the light and the dark preset |

Block, structure and process diagrams have their own [section](../diagrams/index.md).

Two rules hold for every chart. A figure has one panel, so a result with several measures is several figures laid out
side by side by the document. Colour names a role (the subject, the one thing to notice, the context) and never a
rank, so a figure reads the same in greyscale and under colour-vision deficiency.

```{toctree}
:maxdepth: 1
:caption: By question

time-series
comparisons
distributions
categorical
calibration
backtests
```

```{toctree}
:maxdepth: 1
:caption: By the kind of chart

lines
bars
densities
matrices-and-scatters
reliability
```
