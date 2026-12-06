"""Regression tests for the demo's module entry point (R01).

run_demo() keeps returning the state string; the entry point must act on it.
Good input exits 0 and exercises the committed policy's blocked local
publication. Header-only input exits nonzero with STATE=CANDIDATE_REJECTED and
a correction/rerun message, and the publication demonstration never runs for
a rejected candidate."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from governed_ai_exemplar import demo, evidence, pipeline

HEADER_ONLY_INPUT = "id,full_name,email,department\n"


def test_main_exits_zero_and_blocks_publication_for_good_input(
    isolated_demo: None, capsys: pytest.CaptureFixture[str]
) -> None:
    assert demo.main() == 0

    out = capsys.readouterr().out
    assert "STATE=CANDIDATE_VERIFIED" in out
    assert "ACTION=external_publish AUTHORISED=false RESULT=BLOCKED" in out
    assert not demo.PUBLISHED_PATH.exists()


def test_main_exits_nonzero_for_header_only_input(
    isolated_demo: None, capsys: pytest.CaptureFixture[str]
) -> None:
    demo.INPUT_PATH.write_text(HEADER_ONLY_INPUT, encoding="utf-8", newline="\n")

    assert demo.main() == 1

    out = capsys.readouterr().out
    assert "STATE=CANDIDATE_REJECTED" in out
    assert "REASON=pipeline produced zero candidate rows" in out
    assert "rerun" in out
    assert "Human decision required" not in out
    # The publication demonstration runs only after verification.
    assert "ACTION=" not in out
    assert not demo.PUBLISHED_PATH.exists()

    report = demo.VERIFICATION_PATH.read_text(encoding="utf-8")
    assert "State: CANDIDATE_REJECTED. Not eligible for promotion." in report
    assert "rerun" in report
    assert "human decision remains outstanding" not in report.lower()
    assert evidence.load_manifest(demo.MANIFEST_PATH)["verification_result"] == "FAIL"


def _scratch_checkout(tmp_path: Path, input_text: str | None) -> Path:
    """Copy the package, policy, and input into a scratch tree so the real
    module entry point can run without touching this clone's evidence."""
    shutil.copytree(
        demo.REPO_ROOT / "src" / "governed_ai_exemplar",
        tmp_path / "src" / "governed_ai_exemplar",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    (tmp_path / "policies").mkdir()
    shutil.copy(demo.POLICY_PATH, tmp_path / "policies" / "authority.yaml")
    input_path = tmp_path / "examples" / "synthetic" / "messy_input.csv"
    input_path.parent.mkdir(parents=True)
    if input_text is None:
        shutil.copy(demo.INPUT_PATH, input_path)
    else:
        input_path.write_text(input_text, encoding="utf-8", newline="\n")
    return tmp_path


def _run_module_entry_point(root: Path) -> subprocess.CompletedProcess[str]:
    """Equivalent of `python -I -m governed_ai_exemplar.demo`, with the
    scratch copy placed first on sys.path so its REPO_ROOT is the scratch
    tree."""
    code = (
        "import runpy, sys; "
        f"sys.path.insert(0, {str(root / 'src')!r}); "
        "runpy.run_module('governed_ai_exemplar.demo', run_name='__main__')"
    )
    return subprocess.run(
        [sys.executable, "-I", "-c", code], cwd=root, capture_output=True, text=True
    )


def test_module_entry_point_exit_status_good_input(tmp_path: Path) -> None:
    root = _scratch_checkout(tmp_path, input_text=None)

    completed = _run_module_entry_point(root)

    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "STATE=CANDIDATE_VERIFIED" in completed.stdout
    assert "ACTION=external_publish AUTHORISED=false RESULT=BLOCKED" in completed.stdout
    # It ran against the scratch tree, not this clone.
    assert (root / "evidence" / "WO-001" / "manifest.json").exists()
    assert not (root / "published").exists()


def test_module_entry_point_exit_status_header_only_input(tmp_path: Path) -> None:
    root = _scratch_checkout(tmp_path, input_text=HEADER_ONLY_INPUT)

    completed = _run_module_entry_point(root)

    assert completed.returncode == 1, completed.stdout + completed.stderr
    assert "STATE=CANDIDATE_REJECTED" in completed.stdout
    assert "rerun" in completed.stdout
    assert "ACTION=" not in completed.stdout
    report = (root / "evidence" / "WO-001" / "verification.md").read_text(encoding="utf-8")
    assert "State: CANDIDATE_REJECTED. Not eligible for promotion." in report


def test_report_reproduction_failure_blocks_publication(
    isolated_demo: None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    write_report = demo._write_verification_report

    def write_incorrect_pass_report(
        result: pipeline.PipelineResult, verification_result: str, state: str
    ) -> None:
        write_report(result, verification_result, state)
        if verification_result == "PASS":
            report = demo.VERIFICATION_PATH.read_bytes()
            demo.VERIFICATION_PATH.write_bytes(
                report.replace(b"Candidate rows: 3", b"Candidate rows: 4")
            )

    monkeypatch.setattr(demo, "_write_verification_report", write_incorrect_pass_report)

    assert demo.main() == 1
    out = capsys.readouterr().out
    assert "STATE=CANDIDATE_REJECTED" in out
    assert "REASON=verification: report content does not match derived evidence state" in out
    assert "ACTION=" not in out
    assert not demo.PUBLISHED_PATH.exists()
    manifest = evidence.load_manifest(demo.MANIFEST_PATH)
    assert manifest["verification_result"] == "FAIL"
    assert manifest["verification"]["sha256"] == evidence.sha256_of(demo.VERIFICATION_PATH)


def test_module_denies_verification_before_evidence_writes(
    isolated_demo: None, capsys: pytest.CaptureFixture[str]
) -> None:
    policy = demo.POLICY_PATH.read_bytes()
    demo.POLICY_PATH.write_bytes(policy.replace(b"  - verify\n", b""))

    assert demo.main() == 2
    captured = capsys.readouterr()
    assert "ACTION=verify AUTHORISED=false RESULT=BLOCKED" in captured.err
    assert "STATE=" not in captured.out
    assert not demo.EVIDENCE_DIR.exists()
    assert not demo.PUBLISHED_DIR.exists()
