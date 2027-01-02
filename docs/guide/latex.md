# LaTeX and print figures

A figure that goes into a paper or a thesis should be set in the same type as the page, with the same math. One
setting does this for every chart drawn by matplotlib: the text becomes Computer Modern, a title or label may hold
`$...$` math, and the figure can be saved as a PDF or a PGF file that a LaTeX document includes.

## Turning it on

`pw.use(latex=True)` sets it for everything drawn afterwards, and `pw.using(latex=True)` for a block. Charts are
drawn with `backend="matplotlib"`, because only matplotlib hands its text to LaTeX.

```python
with pw.using(latex=True, backend="matplotlib"):
    figure = pw.line(
        load,
        "hour",
        "net_load",
        xticks="hours",
        title=r"Net load $P_t$ over one day",
        ylabel=r"$P_t$ (kW)",
        xlabel="Hour of day",
        size="half",
    )
```

```{image} ../_static/latex/latex-math.svg
:alt: A line of simulated net load over one day, set in Computer Modern, with the symbol P sub t in the title and on the vertical axis
:class: pw-figure
```

The figure above was drawn with TeX. The documentation build has none, so it is a file kept in the repository and
redrawn with `uv run python docs/_latex_figures.py` on a machine that has it.

## What it needs

matplotlib calls `latex`, `dvipng` and Ghostscript. TeX Live, MacTeX or BasicTeX provide them. On macOS pweza also
looks in `/Library/TeX/texbin` when the path does not name TeX. Without all three the figure is still drawn, in
matplotlib's own Computer Modern mathtext, and one warning names the fix; a build never fails for lack of TeX.

## Text from data

Names that come from a table are escaped, so that a `%` or a `#` in a category is printed and does not start a LaTeX
command. Text between a pair of dollar signs is kept as written, so a title may mix words and math.

```python
with pw.using(latex=True, backend="matplotlib"):
    pw.bar(
        scores,
        "model",
        "crps",
        title="Percent and hash signs stay",
        ylabel="CRPS (kW)",
        xlabel="",
        size="half",
    )
```

```{image} ../_static/latex/latex-escaped.svg
:alt: Bars of the CRPS of four models whose names hold a percent sign and a hash sign, printed as written in Computer Modern
:class: pw-figure
```

## Saving for a document

`pw.save` writes `.pdf` with Type 1 fonts embedded and `.pgf`, which a document includes with `\input{figure.pgf}`
so that the text takes the font of the page. The preamble is `amsmath` and `amssymb`. A `.png` is drawn with the same
text. The figure of the first example is saved by name:

```python
pw.save(figure, "net-load.pdf")
pw.save(figure, "net-load.pgf")
```

## Limits

- lets-plot and plotnine cannot hand their text to LaTeX: with `latex=True` a chart on either raises
  `UnsupportedFeatureError` that names `backend="matplotlib"`. lets-plot does draw `$...$` math in a label.
- Diagrams and tables are not set in LaTeX yet.
- A figure draws its LaTeX text whenever it is shown or saved, so a notebook cell needs TeX to display it.
