"""Regression tests for the MEDIUM-1 zero-candidate guard: CANDIDATE_VERIFIED
requires at least one *candidate* row, not merely any row of any kind.

test_demo_empty_input_not_verified.py already covers the header-only case;
this file covers the two cases the pre-fix guard (candidates + exceptions ==
0) missed or that were never exercised directly: a completely empty input
file, and an input whose rows are all invalid (zero candidates, N > 0
exceptions)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from governed_ai_exemplar import demo, evidence


def _isolate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, input_text: str) -> None:
    input_dir = tmp_path / "examples" / "synthetic"
    input_dir.mkdir(parents=True)
    input_path = input_dir / "messy_input.csv"
    input_path.write_text(input_text, encoding="utf-8", newline="\n")

    policies_dir = tmp_path / "policies"
    policies_dir.mkdir()
    policy_path = policies_dir / "authority.yaml"
    shutil.copy(demo.POLICY_PATH, policy_path)

    evidence_dir = tmp_path / "evidence" / demo.WORK_ORDER_ID

    monkeypatch.setattr(demo, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(demo, "INPUT_PATH", input_path)
    monkeypatch.setattr(demo, "POLICY_PATH", policy_path)
    monkeypatch.setattr(demo, "EVIDENCE_DIR", evidence_dir)
    monkeypatch.setattr(demo, "CANDIDATE_PATH", evidence_dir / "candidate_output.csv")
    monkeypatch.setattr(demo, "EXCEPTIONS_PATH", evidence_dir / "exceptions.csv")
    monkeypatch.setattr(demo, "MANIFEST_PATH", evidence_dir / "manifest.json")
    monkeypatch.setattr(demo, "VERIFICATION_PATH", evidence_dir / "verification.md")


def test_completely_empty_input_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _isolate(tmp_path, monkeypatch, "")

    state = demo.run_demo()

    assert state == "CANDIDATE_REJECTED"
    manifest = evidence.load_manifest(demo.MANIFEST_PATH)
    assert manifest["verification_result"] == "FAIL"


def test_all_invalid_rows_is_rejected_not_verified(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The pre-fix guard only fired when candidates AND exceptions were both
    zero. An input whose rows all fail validation produces zero candidates
    and N > 0 exceptions, which cleared that guard and reached
    CANDIDATE_VERIFIED over an empty candidate artifact."""
    _isolate(
        tmp_path,
        monkeypatch,
        "id,full_name,email,department\n"
        "1,No Email,not-an-email,Engineering\n"
        "2,,missing@example.com,Sales\n",
    )

    state = demo.run_demo()

    assert state == "CANDIDATE_REJECTED"
    manifest = evidence.load_manifest(demo.MANIFEST_PATH)
    assert manifest["verification_result"] == "FAIL"
    report = demo.VERIFICATION_PATH.read_text(encoding="utf-8")
    assert "Candidate rows: 0" in report
    assert "Exception rows: 2" in report
    assert "CANDIDATE_VERIFIED" not in report
