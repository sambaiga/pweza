<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/sambaiga/pweza/main/assets/logo/logo-dark.svg">
    <img src="https://raw.githubusercontent.com/sambaiga/pweza/main/assets/logo/logo.svg" alt="pweza: figures, tables and diagrams in one brand" width="420">
  </picture>
</p>

<p align="center">
  <em>One figure, table and diagram standard for Python: lets-plot, plotnine and matplotlib in one brand.</em>
</p>

<p align="center">
  <a href="https://github.com/sambaiga/pweza/actions/workflows/ci.yaml"><img alt="CI" src="https://github.com/sambaiga/pweza/actions/workflows/ci.yaml/badge.svg"></a>
  <a href="pyproject.toml"><img alt="Python" src="https://img.shields.io/badge/python-3.12%20%7C%203.13%20%7C%203.14-0b6470"></a>
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/license-Apache--2.0-0b6470"></a>
  <a href="https://sambaiga.github.io/pweza-docs/"><img alt="Documentation" src="https://img.shields.io/badge/docs-pweza--docs-0b6470"></a>
  <a href="https://github.com/astral-sh/ruff"><img alt="Ruff" src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json"></a>
  <a href="https://github.com/astral-sh/uv"><img alt="uv" src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json"></a>
  <a href="https://www.conventionalcommits.org"><img alt="Conventional Commits" src="https://img.shields.io/badge/commits-conventional-1e293b"></a>
</p>

<p align="center">
  <a href="https://sambaiga.github.io/pweza-docs/"><b>Documentation</b></a> ·
  <a href="https://sambaiga.github.io/pweza-docs/getting-started/quickstart.html">Quickstart</a> ·
  <a href="https://sambaiga.github.io/pweza-docs/guide/index.html">User guide</a> ·
  <a href="https://sambaiga.github.io/pweza-docs/gallery.html">Gallery</a> ·
  <a href="https://sambaiga.github.io/pweza-docs/api/index.html">API</a> ·
  <a href="docs/changelog.md">Changelog</a>
</p>

<p align="center">
  <img src="https://sambaiga.github.io/pweza-docs/_static/gallery/line-letsplot.svg" alt="A line chart with a 90 percent interval, drawn with lets-plot" width="32%">
  <img src="https://sambaiga.github.io/pweza-docs/_static/gallery/heatmap-letsplot.svg" alt="A heatmap of skill by model and horizon" width="32%">
  <img src="https://sambaiga.github.io/pweza-docs/_static/gallery/flow.svg" alt="A block diagram of a forecasting pipeline" width="32%">
</p>

**pweza** draws figures, tables and diagrams so that every one of a report, an article or a post keeps the same colours, sizes and rules. *Pweza* is Swahili for octopus: one body, many arms.

### Built on

<p>
  <img alt="NumPy" src="https://img.shields.io/badge/NumPy-1e293b?logo=numpy&logoColor=white">
  <img alt="pandas" src="https://img.shields.io/badge/pandas-1e293b?logo=pandas&logoColor=white">
  <img alt="lets-plot" src="https://img.shields.io/badge/lets--plot-1e293b">
  <img alt="plotnine" src="https://img.shields.io/badge/plotnine-1e293b">
  <img alt="Matplotlib" src="https://img.shields.io/badge/Matplotlib-1e293b">
  <img alt="Great Tables" src="https://img.shields.io/badge/Great%20Tables-1e293b">
  <img alt="Bootstrap Icons" src="https://img.shields.io/badge/Bootstrap%20Icons-1e293b?logo=bootstrap&logoColor=white">
</p>

---

Most projects draw their figures three ways: a plotting library for charts, another for tables, and hand-drawn code for diagrams, each with its own colours. **pweza gives all three one standard.** You write a chart once, choose lets-plot, plotnine or matplotlib to draw it, and the palette, the sizes and the labelling rules stay the same.

---

## Quick start

Install pweza with the default engine, then draw a forecast with its interval. The data is generated in the snippet.

```bash
pip install "pweza[letsplot]"
```

```python
import numpy as np
import pandas as pd
import pweza as pw

hours = np.arange(24)
load = 52 + 18 * np.sin((hours - 6) / 24 * 2 * np.pi)
frame = pd.DataFrame({"hour": hours, "load": load, "lower": load - 7, "upper": load + 7})

figure = pw.line(frame, "hour", "load", lower="lower", upper="upper", title="Forecast and 90 % interval")
pw.save(figure, "forecast.svg")
```

### The same chart on another engine

```python
pw.line(frame, "hour", "load", backend="matplotlib")  # one chart

with pw.using(backend="plotnine"):  # a block
    pw.line(frame, "hour", "load")

pw.use("ocean")  # a preset for the whole session
```

### A table and a diagram in the same brand

```python
scores = pd.DataFrame({"model": ["persistence", "linear", "neural"], "nrmse": [0.31, 0.22, 0.18]})
pw.metrics(scores, stub="model", lower_is_better=["nrmse"])  # the best value of each metric is marked

pw.flow(
    ["Meter readings", "Features", "Quantile model", "Calibrated forecast"],
    icons=["speedometer2", "sliders", "diagram-3", "graph-up-arrow"],
    highlight=2,
)
```

---

## What pweza offers

| Part | Functions | What you get |
|---|---|---|
| **Charts** | `pw.line`, `pw.bar`, `pw.heatmap`, `pw.dumbbell`, `pw.strip`, `pw.change_bars`, `pw.fan`, `pw.density`, `pw.ridgeline`, `pw.forest`, `pw.reliability`, `pw.folds`, `pw.coverage_width`, `pw.significance`, `pw.coverage`, `pw.pit_ecdf`, `pw.histogram`, `pw.scatter`, `pw.value_curves`, `pw.acf`, `pw.rank_lines`, `pw.contour` | One call, three engines; the engine's own figure comes back |
| **Tables** | `pw.table`, `pw.metrics` | Great Tables in palette roles, with the best value of each metric marked |
| **Diagrams** | `pw.flow`, `pw.stack`, `pw.procedure`, `pw.flowchart`, `pw.contrast`, `pw.lanes`, `pw.timeline`, `pw.nested`, `pw.gauge` | Drawn at their final size, with Bootstrap icons |
| **Style** | `pw.use`, `pw.using`, `pw.preset`, `pw.Style`, `pw.Palette` | Colour by role, with the `ocean`, `night` (dark), `pweza` and `journal` presets |
| **Colour** | `pweza.colour` | OKLab, WCAG contrast and colour-vision simulation, in pure numpy |
| **Export** | `pw.save`, `pw.figure_size` | SVG, PNG and PDF, at a named size: column, half, slide or phone |

A diagram is a plain `Layout` of inch positions that any axes can draw, so another library can place a pweza diagram inside its own figure.

---

## Installation

pweza needs Python 3.12 or newer. The base package depends on numpy only; install the drawing libraries you use as extras.

```bash
pip install "pweza[letsplot]"     # lets-plot, the default engine
pip install "pweza[plotnine]"     # plotnine
pip install "pweza[matplotlib]"   # matplotlib, which the diagrams use
pip install "pweza[tables]"       # Great Tables
pip install "pweza[all]"          # every engine and the optional helpers
```

From source, with [uv](https://docs.astral.sh/uv/):

```bash
git clone https://github.com/sambaiga/pweza && cd pweza
uv sync --all-extras
make check            # ruff, ty, deptry and the tests
```

---

## Documentation

The full documentation is at **[sambaiga.github.io/pweza-docs](https://sambaiga.github.io/pweza-docs/)**.

- [Quickstart](https://sambaiga.github.io/pweza-docs/getting-started/quickstart.html): a first chart, the engines, the styles and the sizes.
- [User guide](https://sambaiga.github.io/pweza-docs/guide/index.html): charts, tables, diagrams, colour and the brand.
- [Gallery](https://sambaiga.github.io/pweza-docs/gallery.html): every chart on every engine, and every diagram.
- [API reference](https://sambaiga.github.io/pweza-docs/api/index.html).

---

## Contributing

Bug reports and feature requests are welcome; please [open an issue](https://github.com/sambaiga/pweza/issues).

```bash
git clone https://github.com/sambaiga/pweza && cd pweza
uv sync --all-extras
make hooks            # git hooks, run by prek
make check            # the full gate
```

Work on a branch and open a pull request against `main`, which is protected. Commit messages and squash titles follow [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, ...), because the changelog is generated from them. A new function needs a test and a Google-style docstring, and a module has one focus; the hooks check the rest.

---

## Contributors

<table>
  <tbody>
    <tr>
      <td align="center" valign="top" width="14.28%">
        <a href="https://github.com/sambaiga">
          <img src="https://avatars.githubusercontent.com/u/338440?v=4" width="100px;" alt="Anthony Faustine"/><br/>
          <sub><b>Anthony Faustine</b></sub>
        </a>
      </td>
    </tr>
  </tbody>
</table>

---

## License

Apache-2.0. The Bootstrap Icons font that ships with pweza is MIT licensed; see [its licence](pweza/diagrams/assets/BOOTSTRAP-ICONS-LICENSE.txt).
