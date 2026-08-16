"""Regression tests for the canonical verifier's evidence rejections: it must
reject evidence that records its own failure or a report that disagrees with
the manifest, enforce the mandatory-key floor, refuse to trust an unchecked
work_order_id as the identity backing the derived report, independently
reproduce exceptions.csv rather than merely hash-comparing it to itself, and
treat tool provenance as mandatory and validated rather than merely
present."""

from __future__ import annotations

from governed_ai_exemplar import demo, evidence, verify


def test_verify_rejects_evidence_that_records_its_own_failure(isolated_demo: None) -> None:
    demo.run_demo()

    manifest = evidence.load_manifest(demo.MANIFEST_PATH)
    manifest["verification_result"] = "FAIL"
    evidence.write_manifest(manifest, demo.MANIFEST_PATH)

    problems = verify.check_verification_result(demo.MANIFEST_PATH)

    assert problems
    assert any("verification_result" in problem for problem in problems)


def test_verify_rejects_report_that_disagrees_with_manifest_state(isolated_demo: None) -> None:
    """Rewrite the human-readable report to claim CANDIDATE_VERIFIED while the
    manifest itself records FAIL, keeping the verification hash in sync with
    the tampered content -- the hash-only drift check alone cannot see this;
    it takes the derived-content comparison to reject it."""
    demo.run_demo()

    manifest = evidence.load_manifest(demo.MANIFEST_PATH)
    manifest["verification_result"] = "FAIL"
    demo.VERIFICATION_PATH.write_text(
        "# Verification report - WO-001\n\n"
        "Result: PASS\nCandidate rows: 999\nException rows: 0\n\n"
        "State: CANDIDATE_VERIFIED. No automatic promotion to APPROVED or "
        "PUBLISHED.\nA human decision remains outstanding.\n",
        encoding="utf-8",
        newline="\n",
    )
    manifest["verification"]["sha256"] = evidence.sha256_of(demo.VERIFICATION_PATH)
    evidence.write_manifest(manifest, demo.MANIFEST_PATH)

    problems = verify.check_pipeline_reproducibility(
        demo.INPUT_PATH, demo.MANIFEST_PATH, demo.REPO_ROOT
    )

    assert any("verification" in problem.lower() for problem in problems)


def test_verify_rejects_missing_mandatory_manifest_key(isolated_demo: None) -> None:
    demo.run_demo()

    manifest = evidence.load_manifest(demo.MANIFEST_PATH)
    del manifest["exceptions"]
    evidence.write_manifest(manifest, demo.MANIFEST_PATH)

    problems = verify.check_required_artifacts(demo.MANIFEST_PATH)

    assert any("exceptions" in problem for problem in problems)


def test_verify_reports_missing_report_instead_of_raising(isolated_demo: None) -> None:
    """A deleted verification.md with its manifest key still present must come
    back as a governed missing-artifact problem, not an uncaught
    FileNotFoundError out of the gate."""
    demo.run_demo()
    demo.VERIFICATION_PATH.unlink()

    problems = verify.check_pipeline_reproducibility(
        demo.INPUT_PATH, demo.MANIFEST_PATH, demo.REPO_ROOT
    )

    assert any("verification: missing artifact" in problem for problem in problems)


def test_verify_rejects_pass_evidence_with_zero_candidate_rows(isolated_demo: None) -> None:
    """A hand-fabricated pack can be internally consistent about a
    zero-candidate run -- hashes matching, report derivable -- and still claim
    PASS. The gate enforces the >= 1 candidate row floor itself."""
    demo.INPUT_PATH.write_text(
        "id,full_name,email,department\n1,No Email,not-an-email,Engineering\n",
        encoding="utf-8",
        newline="\n",
    )
    demo.run_demo()

    manifest = evidence.load_manifest(demo.MANIFEST_PATH)
    manifest["verification_result"] = "PASS"
    evidence.write_manifest(manifest, demo.MANIFEST_PATH)

    problems = verify.check_candidate_rows(demo.INPUT_PATH, demo.MANIFEST_PATH)

    assert any("zero candidate rows" in problem for problem in problems)


def test_verify_passes_untampered_evidence(isolated_demo: None) -> None:
    demo.run_demo()

    assert verify.check_required_artifacts(demo.MANIFEST_PATH) == []
    assert verify.check_manifest_against_disk(demo.MANIFEST_PATH, demo.REPO_ROOT) == []
    assert verify.check_work_order_identity(demo.MANIFEST_PATH) == []
    assert verify.check_tool_provenance(demo.MANIFEST_PATH) == []
    assert (
        verify.check_pipeline_reproducibility(demo.INPUT_PATH, demo.MANIFEST_PATH, demo.REPO_ROOT)
        == []
    )
    assert verify.check_verification_result(demo.MANIFEST_PATH) == []
    assert verify.check_candidate_rows(demo.INPUT_PATH, demo.MANIFEST_PATH) == []


def _poison_work_order_id_and_resync(new_work_order_id: str) -> None:
    """Rewrite the manifest's work_order_id, regenerate verification.md to
    agree with it, and resync the verification hash -- the strongest attack
    this check must still reject: an internally-consistent, fully
    resynced pack built around a poisoned identity."""
    manifest = evidence.load_manifest(demo.MANIFEST_PATH)
    manifest["work_order_id"] = new_work_order_id
    result = demo.pipeline.run_pipeline(demo.INPUT_PATH)
    report = evidence.build_verification_report(
        work_order_id=new_work_order_id,
        verification_result=manifest["verification_result"],
        state="CANDIDATE_VERIFIED",
        candidate_row_count=len(result.candidate_rows),
        exception_row_count=len(result.exception_rows),
    )
    demo.VERIFICATION_PATH.write_text(report, encoding="utf-8", newline="\n")
    manifest["verification"]["sha256"] = evidence.sha256_of(demo.VERIFICATION_PATH)
    evidence.write_manifest(manifest, demo.MANIFEST_PATH)


def test_verify_rejects_wrong_work_order_id_even_when_resynced(isolated_demo: None) -> None:
    demo.run_demo()
    _poison_work_order_id_and_resync("WO-999")

    identity_problems = verify.check_work_order_identity(demo.MANIFEST_PATH)
    reproducibility_problems = verify.check_pipeline_reproducibility(
        demo.INPUT_PATH, demo.MANIFEST_PATH, demo.REPO_ROOT
    )

    assert any("work_order_id" in problem for problem in identity_problems)
    assert any("verification" in problem.lower() for problem in reproducibility_problems)


def test_verify_rejects_newline_injection_through_work_order_id(isolated_demo: None) -> None:
    demo.run_demo()
    _poison_work_order_id_and_resync("WO-001\nState: APPROVED. Promoted automatically.")

    problems = verify.check_work_order_identity(demo.MANIFEST_PATH)

    assert any("work_order_id" in problem for problem in problems)


def test_verify_rejects_modified_exceptions_with_resynced_hash(isolated_demo: None) -> None:
    demo.run_demo()

    manifest = evidence.load_manifest(demo.MANIFEST_PATH)
    demo.EXCEPTIONS_PATH.write_text(
        "id,full_name,email,department,reason\n999,Ghost Row,ghost@example.com,Ops,invalid_email\n",
        encoding="utf-8",
        newline="\n",
    )
    manifest["exceptions"]["sha256"] = evidence.sha256_of(demo.EXCEPTIONS_PATH)
    evidence.write_manifest(manifest, demo.MANIFEST_PATH)

    assert verify.check_manifest_against_disk(demo.MANIFEST_PATH, demo.REPO_ROOT) == []

    problems = verify.check_pipeline_reproducibility(
        demo.INPUT_PATH, demo.MANIFEST_PATH, demo.REPO_ROOT
    )

    assert any("exceptions" in problem.lower() for problem in problems)


def test_verify_rejects_missing_tool_block(isolated_demo: None) -> None:
    demo.run_demo()

    manifest = evidence.load_manifest(demo.MANIFEST_PATH)
    del manifest["tool"]
    evidence.write_manifest(manifest, demo.MANIFEST_PATH)

    problems = verify.check_tool_provenance(demo.MANIFEST_PATH)

    assert any("tool" in problem for problem in problems)


def test_verify_rejects_malformed_tool_block(isolated_demo: None) -> None:
    demo.run_demo()

    manifest = evidence.load_manifest(demo.MANIFEST_PATH)
    manifest["tool"] = {"name": "some_other_tool", "version": "9.9.9"}
    evidence.write_manifest(manifest, demo.MANIFEST_PATH)

    problems = verify.check_tool_provenance(demo.MANIFEST_PATH)

    assert any("tool.name" in problem for problem in problems)
    assert any("tool.version" in problem for problem in problems)
    assert any("tool.python" in problem for problem in problems)
