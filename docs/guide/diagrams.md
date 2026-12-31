# Diagrams

Diagrams are drawn with matplotlib at their final size, in inches, so a label of 8 pt is 8 pt on the page and
type is never rescaled. They carry the palette roles of the figures. Install matplotlib with
`pip install 'pweza[matplotlib]'`; `import pweza` does not load it, so the functions load on first use.

```python
import pweza as pw

pw.flow(
    ["Meter data", "Features", "Model", "Forecast"],
    icons=["speedometer2", "sliders", "diagram-3", "graph-up-arrow"],
    highlight=2,
    links=["clean", "fit", "score"],
    title="Pipeline",
)
pw.stack(["Application", "Library", "Engine"], title="Layers")
```

| Function | Draws |
|---|---|
| `pw.flow` | up to six blocks from left to right, joined by arrows |
| `pw.stack` | up to six layers from top to bottom, joined by arrows that point down |
| `pw.canvas` | a blank canvas in inches, for a diagram of your own |

## Icons

Any icon of [Bootstrap Icons](https://icons.getbootstrap.com/) can sit at the left of a block: pass its name in
`icons`, or `icon="gear"` to `Canvas.block`. The font ships with pweza (MIT licence). A misspelt name raises a
`KeyError` that suggests close names, and `pweza.diagrams.icon_names()` lists them all.

## Reusing a diagram in another library

A diagram is built in three parts that other libraries can use separately:

1. **Layout** (`pweza.diagrams.flow_layout`, `stack_layout`, or a `Layout` you build) is plain data: blocks and
   arrows in inches, with no drawing library involved.
2. **Drawing** (`pweza.diagrams.draw_layout`) draws any layout on an axes you own, in any `Style`.
3. **Builders** (`pw.flow`, `pw.stack`) do both, on a new figure or, with `axes=`, inside one you already have.

```python
fig, axes = plt.subplots(figsize=(8, 3))
axes.set_xlim(0, 8)
axes.set_ylim(0, 3)  # data units are inches
pw.flow(["Data", "Model"], width=3.0, axes=axes, origin=(4.5, 0.5))
```

A library with its own look passes its own `Style` (a `Palette` of its colours and a font) and gets pweza's
diagrams in its branding, so one set of components serves every project.

## Drawing your own

`pw.canvas` returns a `Canvas` whose `block`, `arrow`, `chip`, `header` and `place` methods draw shapes by inch
coordinates; `place` draws a computed layout at an offset, so several diagrams share one canvas.

```python
sheet = pw.canvas(6.3, 2.0)
sheet.header("Forecast and decision", "Two stages, one result")
sheet.block((0.2, 0.4, 2.0, 0.9), "Quantile forecast")
sheet.block((3.0, 0.4, 2.0, 0.9), "Dispatch decision", role="highlight")
sheet.arrow([(2.2, 0.85), (3.0, 0.85)], label="quantiles")
sheet.chip((5.1, 1.35), 1)
```

## Rules the diagrams keep

- **Colour by meaning.** Blocks are subject blue, the one step to notice is highlight orange, support and grey
  recede. Fills are pale tints, and each block carries one strong accent bar.
- **Straight arrows.** An arrow has horizontal and vertical segments only and turns at right angles; a diagonal
  raises an error.
- **Text stays in its block.** Labels wrap to the block's width, and a test measures the drawn text against the
  block's edges.
- **At most six steps.** More raise an error that says to group the rest.
- **Not registered with pyplot.** Each function returns a `Figure` that you pass to `pw.save`.
