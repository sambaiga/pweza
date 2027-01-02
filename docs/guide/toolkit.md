# Toolkit for your own figures

The charts of pweza draw with rules that are useful on their own: round limits, a reference line, a legend under the
axes, an hour axis. `pweza.toolkit` gives them as plain functions for a matplotlib figure that you draw yourself, so
that a hand-made figure matches the charts. Import it with `from pweza import toolkit`. matplotlib is imported when
a function runs and never when pweza is imported.

## One panel, in the style

`styled` sets the matplotlib defaults to a style for a block, and `configure` does it for the whole session. They take
a preset name or a `Style` and follow `pw.use(latex=True)`. `new_panel` makes a figure of the size a panel takes in a
page, so the type is not scaled afterwards; `panel_size` and `golden_height` give the numbers.

```python
from pweza import toolkit

with toolkit.styled():
    figure, axes = toolkit.new_panel(0.48, 0.62)
    axes.plot(hour, load, label="Load")
    axes.plot(hour, forecast, label="Forecast", linestyle="--")
    toolkit.set_value_axis(axes, load)
    toolkit.hour_axis(axes)
    toolkit.tidy(axes)
    toolkit.reference_line(axes, 40, "Mean")
    toolkit.annotate_extremum(axes, peak_hour, peak, "Peak")
    toolkit.legend_below(axes)
```

```{image} ../_static/guide/toolkit-panel.svg
:alt: A line of simulated load over one day with a dashed forecast, a dotted mean, a ringed peak, an hour axis and a legend under the axes
:class: pw-figure
```

## Axes

`set_value_axis` gives a value axis the round limits and ticks that the charts use, with `from_zero`,
`unit_interval`, `floor` and `cap` as in `pw.line`, and leaves the axis alone when nothing finite is shown.
`padded_limits` is the margin rule alone, for code that sets limits itself. `tidy` keeps the left and bottom lines with
outward ticks, and `despine` hides one of them.

## Marks and text

`reference_line` draws a dotted grey line, horizontal or vertical, behind the data. `annotate_extremum` rings a point
and labels it in ink with a white halo. `legend_below` puts the legend in one row under the axes. `bold` returns the
arguments that set text bold under LaTeX and under matplotlib's own renderer, and `tex_safe` escapes text from data
for LaTeX.

## Time axes

`hour_axis` labels hours from 0 to 24 as the time of day, `time_axis` does the same for a day of timestamps, and
`date_axis` puts ticks at the start of each year, quarter or month, unrotated. `fit_ticks` keeps the tick labels of a
finished figure from touching, by turning crowded names and thinning crowded numbers and dates; the charts do this
for themselves.

```python
with toolkit.styled():
    figure, axes = toolkit.new_panel(0.48, 0.62)
    axes.plot(days, demand)
    toolkit.date_axis(axes, "quarters")
    toolkit.tidy(axes)
    toolkit.fit_ticks(figure)
```

```{image} ../_static/guide/toolkit-dates.svg
:alt: Two years of simulated daily demand with ticks at the start of each quarter and no rotation
:class: pw-figure
```

## Scripts

`use_file_backend` draws to files and not to a window, as a script or a server must. Save any of these figures with
`pw.save(figure, "name.pdf")`, which writes the PDF, PGF or PNG with the same text.
