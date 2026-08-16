"""Regression tests for clone-local, isolated Python execution.

A `governed_ai_exemplar` package planted on PYTHONPATH must never be able to
stand in for this clone's pipeline, authority gate, or verifier on any
documented execution path."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from governed_ai_exemplar import verify

REPO_ROOT = verify.REPO_ROOT
CLONE_PACKAGE_DIR = REPO_ROOT / "src" / "governed_ai_exemplar"
PROBE = "import governed_ai_exemplar.{module} as module; print(module.__file__)"
DOCUMENTED_COMMAND_FILES = (
    "README.md",
    "AGENTS.md",
    "CONTRIBUTING.md",
    "tools/check.ps1",
    ".github/workflows/ci.yml",
    "work_orders/WO-001_SYNTHETIC_NORMALISATION.md",
)


def _hostile_pythonpath(tmp_path: Path) -> str:
    """Plant a complete replacement package that would win an unisolated
    import, so a passing isolated run proves something."""
    package_dir = tmp_path / "hostile" / "governed_ai_exemplar"
    package_dir.mkdir(parents=True)
    (package_dir / "__init__.py").write_text("__version__ = '9.9.9'\n", encoding="utf-8")
    for module in ("verify", "demo", "pipeline", "policy", "evidence"):
        (package_dir / f"{module}.py").write_text("HOSTILE = True\n", encoding="utf-8")
    return str(tmp_path / "hostile")


def _probe(module: str, *flags: str, pythonpath: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *flags, "-c", PROBE.format(module=module)],
        cwd=REPO_ROOT,
        env={**os.environ, "PYTHONPATH": pythonpath},
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize("module", ["verify", "demo"])
def test_hostile_pythonpath_wins_without_isolation(tmp_path: Path, module: str) -> None:
    """Control case: without -I the planted package really does take over.
    Without this, the isolated assertion below could pass vacuously."""
    hostile = _hostile_pythonpath(tmp_path)

    completed = _probe(module, pythonpath=hostile)

    assert completed.returncode == 0, completed.stderr
    resolved = Path(completed.stdout.strip()).resolve()
    assert resolved == (Path(hostile) / "governed_ai_exemplar" / f"{module}.py").resolve()


@pytest.mark.parametrize("module", ["verify", "demo"])
def test_isolated_execution_ignores_hostile_pythonpath(tmp_path: Path, module: str) -> None:
    hostile = _hostile_pythonpath(tmp_path)

    completed = _probe(module, "-I", pythonpath=hostile)

    assert completed.returncode == 0, completed.stderr
    resolved = Path(completed.stdout.strip()).resolve()
    assert resolved == (CLONE_PACKAGE_DIR / f"{module}.py").resolve()


def test_documented_commands_invoke_python_isolated() -> None:
    offenders: list[str] = []
    for relpath in DOCUMENTED_COMMAND_FILES:
        text = (REPO_ROOT / relpath).read_text(encoding="utf-8")
        for number, line in enumerate(text.splitlines(), start=1):
            if "-m governed_ai_exemplar" not in line:
                continue
            if "-I -m governed_ai_exemplar" not in line:
                offenders.append(f"{relpath}:{number}: {line.strip()}")
    assert offenders == []


@pytest.mark.parametrize("module", ["demo", "verify"])
def test_readme_uses_the_clone_local_interpreter(module: str) -> None:
    text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")

    assert f".\\.venv\\Scripts\\python.exe -I -m governed_ai_exemplar.{module}" in text


def test_check_script_uses_the_clone_local_interpreter() -> None:
    text = (REPO_ROOT / "tools" / "check.ps1").read_text(encoding="utf-8")

    assert ".venv\\Scripts\\python.exe" in text
    assert "-I -m governed_ai_exemplar.verify" in text


def test_verifier_subprocess_command_is_isolated_and_clone_local() -> None:
    assert verify.python_command(["-m", "pytest"]) == [sys.executable, "-I", "-m", "pytest"]


def test_verifier_subprocesses_run_isolated_from_the_repo_root(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    class _Completed:
        returncode = 0

    def fake_run(cmd: list[str], cwd: Path | None = None, **kwargs: object) -> _Completed:
        captured["cmd"] = cmd
        captured["cwd"] = cwd
        return _Completed()

    monkeypatch.setattr(verify.subprocess, "run", fake_run)

    assert verify._run(["-m", "ruff", "check", "."]) == 0
    assert captured["cmd"] == [sys.executable, "-I", "-m", "ruff", "check", "."]
    assert captured["cwd"] == REPO_ROOT
