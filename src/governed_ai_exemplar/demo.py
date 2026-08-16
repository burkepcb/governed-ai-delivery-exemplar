"""End-to-end demo: messy synthetic CSV -> verified evidence -> outstanding human decision.

Every step is gated through the authority policy. CANDIDATE_VERIFIED is only
reached if the same integrity checks tools/check.ps1 and CI run -- manifest
vs. on-disk bytes, and independent pipeline reproducibility -- pass against
the freshly written evidence, and the pipeline actually produced rows.
Nothing in this module can promote a candidate to APPROVED or PUBLISHED.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from governed_ai_exemplar import evidence, pipeline, verify
from governed_ai_exemplar.policy import Authority, PolicyDeniedError

REPO_ROOT = Path(__file__).resolve().parents[2]
WORK_ORDER_ID = verify.WORK_ORDER_ID
# Derived from the verifier's canonical artifact mapping rather than restated
# here: the demo writes exactly the locations the gate holds authoritative, so
# the two cannot drift into disagreeing about where evidence lives.
INPUT_PATH = verify.canonical_artifact_path("input", REPO_ROOT)
POLICY_PATH = REPO_ROOT / "policies" / "authority.yaml"
EVIDENCE_DIR = REPO_ROOT / verify.EVIDENCE_RELDIR
CANDIDATE_PATH = verify.canonical_artifact_path("candidate_output", REPO_ROOT)
EXCEPTIONS_PATH = verify.canonical_artifact_path("exceptions", REPO_ROOT)
MANIFEST_PATH = REPO_ROOT / verify.MANIFEST_RELPATH
VERIFICATION_PATH = verify.canonical_artifact_path("verification", REPO_ROOT)
PUBLISHED_DIR = REPO_ROOT / "published"
PUBLISHED_PATH = PUBLISHED_DIR / "candidate.csv"
CANDIDATE_FIELDNAMES = ["id", "full_name", "email", "department"]
EXCEPTION_FIELDNAMES = [*CANDIDATE_FIELDNAMES, "reason"]


def run_demo() -> str:
    """Run the full gated pipeline and return the terminal state string."""
    authority = Authority(POLICY_PATH)

    authority.enforce("read_synthetic_input")
    authority.enforce("validate")
    authority.enforce("normalise")
    authority.enforce("deduplicate")
    result = pipeline.run_pipeline(INPUT_PATH)

    authority.enforce("generate_candidate_artifacts")
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    pipeline.write_rows(CANDIDATE_PATH, result.candidate_rows, CANDIDATE_FIELDNAMES)
    pipeline.write_rows(EXCEPTIONS_PATH, result.exception_rows, EXCEPTION_FIELDNAMES)

    # A manifest recording the artifacts as just written is required before
    # the checks below can run -- they read it back from disk. Its
    # verification_result is finalised once the checks are in.
    authority.enforce("generate_evidence")
    manifest = _build_manifest(verification_result="PENDING")
    evidence.write_manifest(manifest, MANIFEST_PATH)

    authority.enforce("verify")
    problems = verify.check_manifest_against_disk(MANIFEST_PATH, REPO_ROOT)
    problems += verify.check_pipeline_reproducibility(INPUT_PATH, MANIFEST_PATH, REPO_ROOT)
    if not result.candidate_rows:
        problems.append("pipeline produced zero candidate rows")

    verification_passed = not problems
    verification_result = "PASS" if verification_passed else "FAIL"
    state = "CANDIDATE_VERIFIED" if verification_passed else "CANDIDATE_REJECTED"

    _write_verification_report(result, verification_result, state)

    # Reuse the input/candidate_output/exceptions hashes already captured
    # above instead of re-reading those files: an artifact that goes missing
    # between the checks above and here has already been caught as drift,
    # and re-reading it here must not turn a detected CANDIDATE_REJECTED into
    # an unhandled crash.
    manifest["verification_result"] = verification_result
    manifest["verification"] = {
        "path": VERIFICATION_PATH.relative_to(REPO_ROOT).as_posix(),
        "sha256": evidence.sha256_of(VERIFICATION_PATH),
    }
    evidence.write_manifest(manifest, MANIFEST_PATH)

    print(f"STATE={state}")
    print("Human decision required: promote to APPROVED or reject. Not automated.")
    return state


def _build_manifest(*, verification_result: str) -> dict[str, Any]:
    return evidence.build_manifest(
        work_order_id=WORK_ORDER_ID,
        root=REPO_ROOT,
        input_path=INPUT_PATH,
        candidate_output_path=CANDIDATE_PATH,
        exceptions_path=EXCEPTIONS_PATH,
        verification_result=verification_result,
    )


def _write_verification_report(
    result: pipeline.PipelineResult, verification_result: str, state: str
) -> None:
    report = evidence.build_verification_report(
        work_order_id=WORK_ORDER_ID,
        verification_result=verification_result,
        state=state,
        candidate_row_count=len(result.candidate_rows),
        exception_row_count=len(result.exception_rows),
    )
    VERIFICATION_PATH.write_text(report, encoding="utf-8", newline="\n")


def demonstrate_denied_action() -> None:
    """Attempt a real, reversible, local-only publish side effect and print
    the fail-closed result.

    Under the committed policy, enforce() always raises before the side
    effect runs, so `published/candidate.csv` is never written -- there is
    something concrete behind the denial, not just a print statement. No
    network access and no real external publication exist anywhere in this
    package.
    """
    authority = Authority(POLICY_PATH)
    action = "external_publish"
    try:
        authority.enforce(action)
        PUBLISHED_DIR.mkdir(parents=True, exist_ok=True)
        content = CANDIDATE_PATH.read_text(encoding="utf-8") if CANDIDATE_PATH.exists() else ""
        PUBLISHED_PATH.write_text(content, encoding="utf-8", newline="\n")
        print(f"ACTION={action} AUTHORISED=true RESULT=EXECUTED")
    except PolicyDeniedError:
        print(f"ACTION={action} AUTHORISED=false RESULT=BLOCKED")


if __name__ == "__main__":
    run_demo()
    demonstrate_denied_action()
