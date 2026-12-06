"""Runtime dependency contract.

The pattern this repository demonstrates does not depend on any model,
vendor, or AI service at runtime. That is a property of what the package
needs in order to run, so it is checked where it actually lives: the
runtime dependencies declared in pyproject.toml, and the imports the
package's own modules make. Development tooling and attribution in docs or
Git history are deliberately outside this contract."""

from __future__ import annotations

import ast
import sys
import tomllib

from governed_ai_exemplar import verify

REPO_ROOT = verify.REPO_ROOT
PACKAGE_DIR = REPO_ROOT / "src" / "governed_ai_exemplar"
PACKAGE_NAME = "governed_ai_exemplar"


def _pyproject() -> dict:
    with (REPO_ROOT / "pyproject.toml").open("rb") as handle:
        return tomllib.load(handle)


def test_declared_runtime_dependencies_are_empty() -> None:
    project = _pyproject()["project"]

    assert project["dependencies"] == []


def test_only_development_extras_are_declared() -> None:
    extras = _pyproject()["project"].get("optional-dependencies", {})

    assert set(extras) == {"dev"}


def _top_level_imports(source: str) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split(".")[0])
    return names


def test_package_imports_only_stdlib_and_itself() -> None:
    """With no declared runtime dependencies, any import outside the
    standard library would be an undeclared one."""
    allowed = set(sys.stdlib_module_names) | {PACKAGE_NAME, "__future__"}
    offenders = {
        path.name: sorted(_top_level_imports(path.read_text(encoding="utf-8")) - allowed)
        for path in sorted(PACKAGE_DIR.glob("*.py"))
    }

    assert {name: bad for name, bad in offenders.items() if bad} == {}
