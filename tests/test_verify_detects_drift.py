from pathlib import Path

from governed_ai_exemplar import verify


def test_check_manifest_against_disk_detects_tampered_artifact(
    canonical_evidence_pack: Path, tmp_path: Path
) -> None:
    assert verify.check_manifest_against_disk(canonical_evidence_pack, tmp_path) == []

    candidate_path = tmp_path / verify.CANONICAL_ARTIFACT_PATHS["candidate_output"]
    candidate_path.write_text("id,name\n1,Tampered\n", encoding="utf-8", newline="\n")

    problems = verify.check_manifest_against_disk(canonical_evidence_pack, tmp_path)
    assert problems
    assert any("drift" in problem.lower() for problem in problems)


def test_check_pipeline_reproducibility_matches_committed_evidence() -> None:
    problems = verify.check_pipeline_reproducibility(
        verify.INPUT_PATH, verify.MANIFEST_PATH, verify.REPO_ROOT
    )

    assert problems == []
