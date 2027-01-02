# Axes and ticks

An axis says where a quantity starts, where it ends and at which values the reader can read it. pweza chooses all three by rule, so a chart needs no per-chart setting, and gives each rule an option for the case where the rule is not what the message needs. The data below are simulated.

## Round ticks from the data

The vertical axis runs between round numbers with about four ticks, and always holds the data, the band and every marked level. The step is 1, 2, 2.5, 5 or 10 times a power of ten (`pweza.axes.round_step`). The horizontal axis of a numeric column gets whole-number ticks when the data are whole numbers and round steps otherwise.

```python
pw.line(
    load,
    "hour",
    "load",
    title="Round ticks from the data",
    ylabel="Load (kW)",
    xlabel="Hour",
    size="half",
)
```

```{image} ../_static/guide/axes-default.svg
:alt: A line of load over one day with four round ticks on the vertical axis and ticks every five hours on the horizontal axis
:class: pw-figure
```

## Ticks you choose

`xticks` sets the positions on the horizontal axis and `yticks` on the vertical axis. `xticks="hours"` gives the ticks of one day at 0, 6, 12, 18 and 24. The vertical axis widens to hold every tick that was asked for, so a tick is never outside the plot. Both options are on `pw.line`, `pw.fan` and `pw.acf`.

```python
pw.line(
    load,
    "hour",
    "load",
    xticks="hours",
    title='xticks="hours"',
    ylabel="Load (kW)",
    xlabel="Hour",
    size="half",
)
pw.line(
    load,
    "hour",
    "load",
    xticks=range(0, 25, 3),
    yticks=[20, 40, 60],
    title="Positions you choose",
    ylabel="Load (kW)",
    xlabel="Hour",
    size="half",
)
```

::::{grid} 1 1 2 2
:gutter: 2
:::{grid-item}
```{image} ../_static/guide/axes-hours.svg
:alt: A line of load over one day with ticks at 0, 6, 12, 18 and 24 hours
:class: pw-figure
```
:::
:::{grid-item}
```{image} ../_static/guide/axes-positions.svg
:alt: A line of load over one day with ticks every three hours and at 20, 40 and 60 kW
:class: pw-figure
```
:::
::::

## Whole numbers

A column of whole numbers, such as years or counts, never gets a half tick: 2019.5 is not a year. The text of a tick has no thousands separator, so a year reads 2024 and not 2,024.

```python
pw.line(
    counts,
    "year",
    "outages",
    title="Whole years, no half years",
    ylabel="Outages",
    xlabel="Year",
    size="half",
)
```

```{image} ../_static/guide/axes-whole-numbers.svg
:alt: A falling line of outages a year with a tick at every other year from 2015 to 2024 and no half years
:class: pw-figure
```

## Where the axis starts

A quantity that cannot be negative, such as an error or a width, reads best from zero, and a rate from 0 to 1. `from_zero=True` starts the vertical axis at 0 and `unit_interval=True` fixes it to 0 to 1. A logarithmic axis, `log=True`, runs between whole powers of ten with a tick at each; it has no zero, so it refuses the two options above.

```python
pw.line(
    horizon,
    "horizon",
    "error",
    from_zero=True,
    title="from_zero",
    ylabel="Error (kW)",
    xlabel="Horizon (h)",
    size="half",
)
pw.line(
    horizon,
    "horizon",
    "coverage",
    unit_interval=True,
    title="unit_interval",
    ylabel="Coverage",
    xlabel="Horizon (h)",
    size="half",
)
pw.line(
    horizon,
    "horizon",
    "decay",
    log=True,
    title="log",
    ylabel="Remaining (%)",
    xlabel="Horizon (h)",
    size="half",
)
```

::::{grid} 1 1 2 2
:gutter: 2
:::{grid-item}
```{image} ../_static/guide/axes-from-zero.svg
:alt: A rising line of error against the horizon on a vertical axis that starts at zero
:class: pw-figure
```
:::
:::{grid-item}
```{image} ../_static/guide/axes-unit-interval.svg
:alt: A falling line of coverage against the horizon on a vertical axis from 0 to 1
:class: pw-figure
```
:::
:::{grid-item}
```{image} ../_static/guide/axes-log.svg
:alt: A falling line of the remaining share against the horizon on a logarithmic vertical axis with a tick at each power of ten
:class: pw-figure
```
:::
::::

## One scale for several figures

Figures that are read side by side need one vertical scale. `pw.shared_limits` returns the limits and ticks that hold the values of every figure, and `limits=` on `pw.line` and `pw.fan` takes them; the two figures of [Shared limits and texture](charts.md#shared-limits-and-texture) show the effect.

## The functions behind the rules

`pweza.axes` holds the rules as functions that work on their own: `nice_limits`, `round_step`, `integer_ticks`, `horizontal_ticks`, `log_limits`, `resolve_ticks`, `with_ticks` and `tick_text`. The [utilities](utilities.md#ticks-and-limits) page shows them.
