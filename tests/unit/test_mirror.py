"""The tests mirror the source tree: each module of the package has a test module at the same path."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

WITHOUT_MIRROR = frozenset(
    {
        "charts/bar.py",
        "charts/dumbbell.py",
        "charts/line.py",
        "charts/strip.py",
        "choices.py",
        "colour/contrast.py",
        "colour/convert.py",
        "colour/ramps.py",
        "colour/vision.py",
        "diagrams/arrange.py",
        "diagrams/badges.py",
        "diagrams/builders.py",
        "diagrams/captions.py",
        "diagrams/components.py",
        "diagrams/fills.py",
        "diagrams/icons.py",
        "diagrams/layout.py",
        "diagrams/lines.py",
        "diagrams/plotarea.py",
        "diagrams/procedures.py",
        "diagrams/scene.py",
        "diagrams/shapes.py",
        "diagrams/sheet.py",
        "diagrams/sidebyside.py",
        "diagrams/typesetting.py",
        "tables/build.py",
        "tables/theme.py",
    }
)


def modules_without_mirror() -> set[str]:
    """Modules of the package that have no ``test_<name>.py`` at the mirrored path under ``tests/unit``.

    Returns:
        Module paths relative to the package, such as ``charts/bar.py``.
    """
    package = ROOT / "pweza"
    missing = set()
    for module in package.rglob("*.py"):
        if module.name == "__init__.py":
            continue
        relative = module.relative_to(package)
        if not (ROOT / "tests" / "unit" / relative.parent / f"test_{relative.name}").exists():
            missing.add(relative.as_posix())
    return missing


def test_a_new_module_brings_its_mirrored_test_module():
    new = modules_without_mirror() - WITHOUT_MIRROR
    assert not new, f"add tests/unit/<path>/test_<name>.py for: {sorted(new)}"


def test_the_list_of_exceptions_only_shrinks():
    stale = WITHOUT_MIRROR - modules_without_mirror()
    assert not stale, f"these modules now have a mirror; remove them from WITHOUT_MIRROR: {sorted(stale)}"
