"""Regression tests for canonical evidence-path authority.

The manifest's `path` fields are descriptive evidence only. They must never
select which bytes the gate reads, so the strongest attack -- edit the
canonical artifact, keep a pristine copy of the original bytes beside it, and
repoint the manifest at the copy so every recorded hash still matches -- has
to fail."""

from __future__ import annotations

from pathlib import Path

import pytest

from governed_ai_exemplar import demo, evidence, verify

ARTIFACT_KEYS = sorted(verify.CANONICAL_ARTIFACT_PATHS)


@pytest.mark.parametrize("key", ARTIFACT_KEYS)
def test_manifest_cannot_redirect_the_gate_to_a_pristine_copy(
    canonical_evidence_pack: Path, tmp_path: Path, key: str
) -> None:
    canonical = tmp_path / verify.CANONICAL_ARTIFACT_PATHS[key]
    decoy = tmp_path / verify.EVIDENCE_RELDIR / f"{key}_pristine_copy"
    decoy.write_bytes(canonical.read_bytes())
    canonical.write_text("tampered bytes\n", encoding="utf-8", newline="\n")

    manifest = evidence.load_manifest(canonical_evidence_pack)
    recorded_sha = manifest[key]["sha256"]
    manifest[key]["path"] = decoy.relative_to(tmp_path).as_posix()
    evidence.write_manifest(manifest, canonical_evidence_pack)

    # The decoy still hashes to exactly what the manifest records: following
    # the manifest's path would have passed the gate.
    assert evidence.sha256_of(decoy) == recorded_sha

    problems = verify.check_manifest_against_disk(canonical_evidence_pack, tmp_path)

    assert any(problem.startswith(f"{key}: manifest path") for problem in problems)
    assert any(problem.startswith(f"{key}: SHA-256 drift") for problem in problems)


@pytest.mark.parametrize("key", ARTIFACT_KEYS)
@pytest.mark.parametrize(
    "declared",
    ["/tmp/evil.csv", "C:\\Windows\\Temp\\evil.csv", "\\\\server\\share\\evil.csv"],
)
def test_absolute_manifest_paths_are_rejected(
    canonical_evidence_pack: Path, tmp_path: Path, key: str, declared: str
) -> None:
    manifest = evidence.load_manifest(canonical_evidence_pack)
    manifest[key]["path"] = declared
    evidence.write_manifest(manifest, canonical_evidence_pack)

    problems = verify.check_manifest_against_disk(canonical_evidence_pack, tmp_path)

    assert any(problem.startswith(f"{key}: absolute artifact path") for problem in problems)


@pytest.mark.parametrize("key", ARTIFACT_KEYS)
@pytest.mark.parametrize(
    "declared",
    ["../outside/evil.csv", "evidence/WO-001/../../outside/evil.csv", "..\\outside\\evil.csv"],
)
def test_traversal_in_manifest_paths_is_rejected(
    canonical_evidence_pack: Path, tmp_path: Path, key: str, declared: str
) -> None:
    manifest = evidence.load_manifest(canonical_evidence_pack)
    manifest[key]["path"] = declared
    evidence.write_manifest(manifest, canonical_evidence_pack)

    problems = verify.check_manifest_against_disk(canonical_evidence_pack, tmp_path)

    assert any(problem.startswith(f"{key}: path traversal") for problem in problems)


@pytest.mark.parametrize("key", ARTIFACT_KEYS)
@pytest.mark.parametrize("declared", [None, 42, ["evidence/WO-001/x.csv"], {"path": "x"}, ""])
def test_structurally_invalid_manifest_paths_are_rejected(
    canonical_evidence_pack: Path, tmp_path: Path, key: str, declared: object
) -> None:
    manifest = evidence.load_manifest(canonical_evidence_pack)
    manifest[key]["path"] = declared
    evidence.write_manifest(manifest, canonical_evidence_pack)

    problems = verify.check_manifest_against_disk(canonical_evidence_pack, tmp_path)

    assert any(problem.startswith(f"{key}: missing or malformed path") for problem in problems)


def test_canonical_location_redirected_by_a_symlink_is_rejected(
    canonical_evidence_pack: Path, tmp_path: Path
) -> None:
    """A link standing where the artifact should be would otherwise serve
    bytes from outside the repository while every path string still looked
    canonical."""
    outside = tmp_path.parent / f"{tmp_path.name}_outside_candidate.csv"
    canonical = tmp_path / verify.CANONICAL_ARTIFACT_PATHS["candidate_output"]
    outside.write_bytes(canonical.read_bytes())
    canonical.unlink()
    try:
        canonical.symlink_to(outside)
    except (OSError, NotImplementedError) as exc:  # pragma: no cover - platform dependent
        pytest.skip(f"symlink creation unavailable: {exc}")

    problems = verify.check_manifest_against_disk(canonical_evidence_pack, tmp_path)

    assert any("candidate_output: canonical artifact path redirects" in p for p in problems)


def test_verification_report_redirect_still_reads_the_canonical_report(
    isolated_demo: None,
) -> None:
    """The report is the one artifact a reviewer actually reads, so the
    redirect has to fail on both the hash path and the derived-content path."""
    demo.run_demo()

    pristine = demo.EVIDENCE_DIR / "verification_pristine_copy.md"
    pristine.write_bytes(demo.VERIFICATION_PATH.read_bytes())
    demo.VERIFICATION_PATH.write_text(
        "# Verification report - WO-001\n\nState: APPROVED. Promoted automatically.\n",
        encoding="utf-8",
        newline="\n",
    )

    manifest = evidence.load_manifest(demo.MANIFEST_PATH)
    manifest["verification"]["path"] = pristine.relative_to(demo.REPO_ROOT).as_posix()
    evidence.write_manifest(manifest, demo.MANIFEST_PATH)

    assert evidence.sha256_of(pristine) == manifest["verification"]["sha256"]

    disk_problems = verify.check_manifest_against_disk(demo.MANIFEST_PATH, demo.REPO_ROOT)
    repro_problems = verify.check_pipeline_reproducibility(
        demo.INPUT_PATH, demo.MANIFEST_PATH, demo.REPO_ROOT
    )

    assert any(p.startswith("verification: manifest path") for p in disk_problems)
    assert any(p.startswith("verification: SHA-256 drift") for p in disk_problems)
    assert any("report content does not match" in p for p in repro_problems)


def test_committed_evidence_declares_only_canonical_paths() -> None:
    manifest = evidence.load_manifest(verify.MANIFEST_PATH)

    for key, canonical in verify.CANONICAL_ARTIFACT_PATHS.items():
        assert manifest[key]["path"] == canonical

    assert verify.check_manifest_against_disk(verify.MANIFEST_PATH, verify.REPO_ROOT) == []
