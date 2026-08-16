"""Shared fixtures: point every demo path constant at a scratch tree so
tests never write into this repository's own evidence directory."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from governed_ai_exemplar import demo, evidence, verify


@pytest.fixture()
def isolated_demo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    input_dir = tmp_path / "examples" / "synthetic"
    input_dir.mkdir(parents=True)
    input_path = input_dir / "messy_input.csv"
    shutil.copy(demo.INPUT_PATH, input_path)

    policies_dir = tmp_path / "policies"
    policies_dir.mkdir()
    policy_path = policies_dir / "authority.yaml"
    shutil.copy(demo.POLICY_PATH, policy_path)

    evidence_dir = tmp_path / "evidence" / demo.WORK_ORDER_ID
    published_dir = tmp_path / "published"

    monkeypatch.setattr(demo, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(demo, "INPUT_PATH", input_path)
    monkeypatch.setattr(demo, "POLICY_PATH", policy_path)
    monkeypatch.setattr(demo, "EVIDENCE_DIR", evidence_dir)
    monkeypatch.setattr(demo, "CANDIDATE_PATH", evidence_dir / "candidate_output.csv")
    monkeypatch.setattr(demo, "EXCEPTIONS_PATH", evidence_dir / "exceptions.csv")
    monkeypatch.setattr(demo, "MANIFEST_PATH", evidence_dir / "manifest.json")
    monkeypatch.setattr(demo, "VERIFICATION_PATH", evidence_dir / "verification.md")
    monkeypatch.setattr(demo, "PUBLISHED_DIR", published_dir)
    monkeypatch.setattr(demo, "PUBLISHED_PATH", published_dir / "candidate.csv")


@pytest.fixture()
def canonical_evidence_pack(tmp_path: Path) -> Path:
    """Write an evidence pack at the canonical artifact locations under
    tmp_path and return its manifest path.

    The artifact contents are placeholders: the tests using this fixture
    exercise path authority and hash drift, not pipeline output."""
    for key, relpath in verify.CANONICAL_ARTIFACT_PATHS.items():
        path = tmp_path / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{key} original bytes\n", encoding="utf-8", newline="\n")

    manifest = evidence.build_manifest(
        work_order_id=verify.WORK_ORDER_ID,
        root=tmp_path,
        input_path=tmp_path / verify.CANONICAL_ARTIFACT_PATHS["input"],
        candidate_output_path=tmp_path / verify.CANONICAL_ARTIFACT_PATHS["candidate_output"],
        exceptions_path=tmp_path / verify.CANONICAL_ARTIFACT_PATHS["exceptions"],
        verification_result="PASS",
        verification_path=tmp_path / verify.CANONICAL_ARTIFACT_PATHS["verification"],
    )
    manifest_path = tmp_path / verify.MANIFEST_RELPATH
    evidence.write_manifest(manifest, manifest_path)
    return manifest_path
