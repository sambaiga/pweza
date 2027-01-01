"""Tests of the size gate of modules and functions."""

import ast
import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

pytestmark = pytest.mark.unit

ROOT = Path(__file__).resolve().parents[2]


def load_check_size() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_size", ROOT / "scripts" / "check_size.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_size = load_check_size()


def package_with(tmp_path: Path, source: str) -> Path:
    folder = tmp_path / "pweza"
    folder.mkdir()
    module = folder / "module.py"
    module.write_text(source, encoding="utf-8")
    return module


def test_the_package_itself_is_within_its_limits():
    assert check_size.main([]) == 0


def test_a_function_over_the_limit_is_reported_with_its_dotted_name(tmp_path):
    body = "".join(f"        value{index} = {index}\n" for index in range(check_size.MAX_FUNCTION_LINES))
    module = package_with(tmp_path, f"class Model:\n    def fit(self):\n{body}")
    problems = check_size.find_violations(tmp_path, [module])
    assert len(problems) == 1 and problems[0].startswith("pweza/module.py::Model.fit:")


def test_a_module_over_the_limit_is_reported(tmp_path):
    module = package_with(tmp_path, "value = 1\n" * (check_size.MAX_MODULE_LINES + 1))
    assert check_size.find_violations(tmp_path, [module]) == [
        f"pweza/module.py: {check_size.MAX_MODULE_LINES + 1} lines, over the limit of {check_size.MAX_MODULE_LINES}"
    ]


def test_a_baseline_lets_a_module_stay_at_its_size_but_not_grow(tmp_path, monkeypatch):
    module = package_with(tmp_path, "value = 1\n" * (check_size.MAX_MODULE_LINES + 5))
    monkeypatch.setattr(check_size, "MODULE_BASELINE", {"pweza/module.py": check_size.MAX_MODULE_LINES + 5})
    assert check_size.find_violations(tmp_path, [module]) == []
    module.write_text("value = 1\n" * (check_size.MAX_MODULE_LINES + 6), encoding="utf-8")
    assert len(check_size.find_violations(tmp_path, [module])) == 1


def test_nested_functions_are_measured_under_their_parents():
    sizes = check_size.function_sizes(ast.parse("def outer():\n    def inner():\n        return 1\n    return inner\n"))
    assert sizes == {"outer": 4, "outer.inner": 2}
