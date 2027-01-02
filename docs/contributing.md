# Contributing

```bash
git clone https://github.com/sambaiga/pweza && cd pweza
uv sync
make check        # lint, types, import layers, tests
```

## How the code is organised

The layout follows twiga and kobe: the package at the repository root with `py.typed`, `tests/` mirroring it,
`scripts/` for development helpers, and every command run with `uv run`.

| Layer (lowest first) | Modules | Job |
|---|---|---|
| Declarations | `choices`, `errors`, `brand/` | Names, exceptions and generated tokens. No logic. |
| Colour maths | `colour/` | Pure numpy: conversions, contrast, colour-vision simulation, ramps. |
| Palette and type | `palette`, `typefaces` | Colours by role, bundled fonts. |
| Style | `style` | The palette, fonts, type scale, line weights and aspects that a figure reads. |
| Sizes and text | `sizes`, `labels`, `axes`, `frames` | Named sizes, sentence case, round axis limits and tick text, checks on the data frame. All pure. |
| Computation | `summaries`, `densities`, `calibration`, `repel` | Reductions and geometry that return data. No drawing library. |
| Settings | `settings` | The current style and engine, set with `use` and `using`. |
| Engines and checks | `engines/`, `lint`, `provenance` | The grammar adapter (lets-plot and plotnine), the matplotlib engine, the figure lint, provenance records. |
| Export | `export` | `save` with alt text. |
| Drawing | `charts/`, `tables/`, `diagrams/`, `toolkit/` | What a user calls. A diagram is pure `Layout` data drawn by `draw_layout`; the toolkit is the charts' matplotlib rules as functions for a user's own axes, imported lazily. |
| Entry points | `preview`, `cli` | Thin: parse, call the layers below, print. |

The contracts in `pyproject.toml`, checked by `make layers` (import-linter) in CI and the pre-push hook, are:

1. **Layers.** Imports point down this table and never up; modules on one row do not import each other.
2. **Drawing libraries.** Only the figure layers and their helpers import matplotlib; only the engines and the export
   import lets-plot and plotnine. Everything below them returns data.
3. **Colour maths** needs only numpy.
4. **Diagram layouts** are plain geometry: a diagram module that imports no drawing library is listed as such, and the
   test in `tests/unit/test_organisation.py` fails when a module is missing from the layers or from that list.

Lazy imports inside a function count as imports; only imports under `TYPE_CHECKING` are ignored. A module is named for
its one job and never `utils`, `helpers`, `misc`, `common`, `types`, `state` or `text`, and no module starts with an underscore.

Where new code goes:

1. Search first (`rg`), in pweza and in the repository that needs it. Extend the module that already has the focus.
2. A new module only when no focus fits. Name it for its one job (`axes`, `sizes`, `procedures`), never `utils` or
   `helpers`, and never as a lazily exported function (`flow`, `canvas`), which would shadow it.
3. A new chart is a module in `charts/` with a spec dataclass, `draw_grammar` and `draw_matplotlib`; a new diagram is a
   pure layout function in `diagrams/` and a lazy export.
4. About 400 lines is the size to watch; split by responsibility, not by line count.

## Standards

- One focus per module, stated in its docstring; imports point down the layers and never up.
- Names say what a thing is. No leading underscore on constants, functions or modules, and no single-letter names
  except the symbol of a formula that the docstring defines.
- Google docstrings on every public name, with `Args:`, `Returns:` and `Raises:`, and an `Examples:` section where it
  helps; the examples run as tests. Nested helpers need them too (`scripts/check_docstrings.py`, 90 per cent).
- A test for every function: known answers, edge cases and the documented errors. A fix has a regression test that
  fails on the old code.
- `tests/unit/` mirrors the package: `pweza/sizes.py` is tested in `tests/unit/test_sizes.py`,
  `pweza/charts/line.py` in `tests/unit/charts/`, `pweza/engines/pyplot.py` in `tests/unit/engines/`.
  `tests/unit/test_mirror.py` fails when a new module has no `test_<name>.py` at its mirrored path. Modules that
  predate the rule are listed in `WITHOUT_MIRROR`; the list may only shrink, so a test that is moved to its mirror
  path must also be removed from it.
- A module has at most 1000 lines and a function at most 150 (`scripts/check_size.py`).
- Snapshots (`tests/snapshots/`) hold the specification of a chart and the layout of a diagram. When a change to one
  is intended, run `PWEZA_UPDATE_SNAPSHOTS=1 uv run pytest tests/unit/test_snapshots.py` and review the JSON
  difference in the pull request.
- A chart enters pweza when two projects need it and it names no domain object.
- No domain words in the library: feeders and forecasts belong to the gallery's data, not to a chart.

## Pull requests

Work on a branch, use conventional commit titles, and open a pull request; main is changed only through them.
Stage explicit paths. Commits carry no co-author trailer for an assistant.
Build the documentation with `uv run sphinx-build -b html docs docs/_build/html -W`.
After a change, review it before asking for a merge: read the diff for the neighbours of every bug found, check the
docs and the changelog, and run `make check`.
