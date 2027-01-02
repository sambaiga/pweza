"""Tests that the organisation contracts of pyproject.toml cover every module and that module names say what they do."""

from pathlib import Path
import re
import tomllib

import pytest

pytestmark = pytest.mark.unit

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "pweza"
CONTRACTS = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["importlinter"]["contracts"]
VAGUE_NAMES = {"utils", "helpers", "misc", "common", "types", "state", "text"}


def contract(start: str) -> dict:
    return next(entry for entry in CONTRACTS if entry["name"].startswith(start))


def modules_of_package() -> list[str]:
    return sorted(path.stem for path in PACKAGE.glob("*.py") if path.stem != "__init__") + sorted(
        path.name for path in PACKAGE.iterdir() if path.is_dir() and (path / "__init__.py").exists()
    )


def test_every_module_and_package_is_placed_in_a_layer():
    layered = {name.removeprefix("pweza.") for row in contract("Layers")["layers"] for name in row.split(" | ")}
    assert set(modules_of_package()) - layered == set()


def test_every_layer_names_a_module_that_exists():
    layered = {name.removeprefix("pweza.") for row in contract("Layers")["layers"] for name in row.split(" | ")}
    assert layered - set(modules_of_package()) == set()


def test_a_diagram_module_that_imports_no_drawing_library_is_listed_as_plain_geometry():
    geometry = {name.removeprefix("pweza.diagrams.") for name in contract("Diagram layouts")["source_modules"]}
    drawing = re.compile(r"^\s*(import|from) matplotlib", re.MULTILINE)
    plain = {
        path.stem
        for path in (PACKAGE / "diagrams").glob("*.py")
        if path.stem != "__init__" and not drawing.search(path.read_text(encoding="utf-8"))
    }
    assert plain - geometry == set(), "add the module to the diagram geometry contract in pyproject.toml"
    assert geometry - plain == set(), "a module in the geometry contract imports matplotlib; remove it from the list"


def test_no_module_has_a_vague_or_underscored_name():
    names = [path for path in PACKAGE.rglob("*.py") if path.stem != "__init__"]
    assert [path for path in names if path.stem in VAGUE_NAMES or path.stem.startswith("_")] == []


def test_the_library_drawing_libraries_are_only_named_by_the_layers_allowed_to_import_them():
    forbidden = contract("Only the engines")["forbidden_modules"]
    assert forbidden == ["lets_plot", "plotnine"]
    sources = {name.removeprefix("pweza.") for name in contract("Only the engines")["source_modules"]}
    assert not sources & {"engines", "export"}
