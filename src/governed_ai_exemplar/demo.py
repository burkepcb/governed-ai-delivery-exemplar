"""End-to-end demo: messy synthetic CSV -> verified evidence -> outstanding human decision.

The demo checks each declared action against the authority policy before it
runs that step. It reaches CANDIDATE_VERIFIED only when the manifest matches
the bytes just written, a rerun of the same pipeline reproduces the
candidate and exception outputs and the report, and the pipeline produced
at least one candidate row. The canonical verifier
(`python -I -m governed_ai_exemplar.verify`) also runs lint and tests and
checks the completed evidence.

Before writing evidence, the demo checks each evidence destination. The
module entry point also checks the publication destination at this point
when the policy allows the local simulation.

Nothing in this module can promote a candidate to APPROVED or PUBLISHED: a
human owns that decision. Run as a module, the process exits 0 only for
CANDIDATE_VERIFIED, and the local publication demonstration runs only after
the candidate has been verified.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from governed_ai_exemplar import evidence, pipeline, verify
from governed_ai_exemplar.policy import Authority, PolicyDeniedError, PolicyError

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
PUBLISHED_RELPATH = "published/candidate.csv"
PUBLISHED_DIR = REPO_ROOT / "published"
PUBLISHED_PATH = REPO_ROOT / PUBLISHED_RELPATH
CANDIDATE_FIELDNAMES = ["id", "full_name", "email", "department"]
EXCEPTION_FIELDNAMES = [*CANDIDATE_FIELDNAMES, "reason"]

VERIFIED = "CANDIDATE_VERIFIED"
REJECTED = "CANDIDATE_REJECTED"
REJECTION_GUIDANCE = (
    "Candidate rejected: not eligible for promotion. Correct the input "
    f"({verify.CANONICAL_ARTIFACT_PATHS['input']}) or the pipeline, then rerun "
    "python -I -m governed_ai_exemplar.demo."
)


class UnsafeDestinationError(Exception):
    """Raised before any write when an output location is unsafe to write."""


def _evidence_destinations() -> list[tuple[str, Path, str]]:
    return [
        ("candidate_output", CANDIDATE_PATH, verify.CANONICAL_ARTIFACT_PATHS["candidate_output"]),
        ("exceptions", EXCEPTIONS_PATH, verify.CANONICAL_ARTIFACT_PATHS["exceptions"]),
        ("verification", VERIFICATION_PATH, verify.CANONICAL_ARTIFACT_PATHS["verification"]),
        ("manifest", MANIFEST_PATH, verify.MANIFEST_RELPATH),
    ]


def preflight_evidence_destinations() -> list[str]:
    """Check every evidence output location before any of them is written."""
    problems: list[str] = []
    for key, path, expected in _evidence_destinations():
        problems += verify.destination_problems(key, path, REPO_ROOT, expected)
    return problems


def run_demo() -> str:
    """Run the full gated pipeline and return the terminal state string."""
    authority = Authority(POLICY_PATH)

    problems = preflight_evidence_destinations()
    if problems:
        raise UnsafeDestinationError("; ".join(problems))

    authority.enforce("read_synthetic_input")
    authority.enforce("validate")
    authority.enforce("normalise")
    authority.enforce("deduplicate")
    result = pipeline.run_pipeline(INPUT_PATH)

    authority.enforce("generate_candidate_artifacts")
    authority.enforce("generate_evidence")
    authority.enforce("verify")
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    pipeline.write_rows(CANDIDATE_PATH, result.candidate_rows, CANDIDATE_FIELDNAMES)
    pipeline.write_rows(EXCEPTIONS_PATH, result.exception_rows, EXCEPTION_FIELDNAMES)

    # Include the proposed report in the pending evidence, so the checks
    # cover its bytes and derived content before the manifest can record PASS.
    proposed_result = "PASS" if result.candidate_rows else "FAIL"
    state = VERIFIED if result.candidate_rows else REJECTED
    _write_verification_report(result, proposed_result, state)
    manifest = _build_manifest(verification_result="PENDING")
    evidence.write_manifest(manifest, MANIFEST_PATH)

    problems = verify.check_required_artifacts(MANIFEST_PATH)
    problems += verify.check_manifest_against_disk(MANIFEST_PATH, REPO_ROOT)
    problems += verify.check_pipeline_reproducibility(
        INPUT_PATH, MANIFEST_PATH, REPO_ROOT, expected_verification_result=proposed_result
    )
    if not result.candidate_rows:
        problems.append("pipeline produced zero candidate rows")

    if problems and state == VERIFIED:
        state = REJECTED
        _write_verification_report(result, "FAIL", state)
        manifest["verification"] = {
            "path": VERIFICATION_PATH.relative_to(REPO_ROOT).as_posix(),
            "sha256": evidence.sha256_of(VERIFICATION_PATH),
        }
    manifest["verification_result"] = "PASS" if state == VERIFIED else "FAIL"
    evidence.write_manifest(manifest, MANIFEST_PATH)

    print(f"STATE={state}")
    if state == VERIFIED:
        print("Human decision required: promote to APPROVED or reject. Not automated.")
    else:
        for problem in problems:
            print(f"REASON={problem}")
        print(REJECTION_GUIDANCE)
    return state


def _build_manifest(*, verification_result: str) -> dict[str, Any]:
    return evidence.build_manifest(
        work_order_id=WORK_ORDER_ID,
        root=REPO_ROOT,
        input_path=INPUT_PATH,
        candidate_output_path=CANDIDATE_PATH,
        exceptions_path=EXCEPTIONS_PATH,
        verification_result=verification_result,
        verification_path=VERIFICATION_PATH,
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


def _publication_destination_problems() -> list[str]:
    return verify.destination_problems("published", PUBLISHED_PATH, REPO_ROOT, PUBLISHED_RELPATH)


def demonstrate_denied_action() -> None:
    """Attempt a real, reversible, local-only publish side effect and print
    the fail-closed result.

    Under the committed policy, enforce() always raises before the side
    effect runs, so `published/candidate.csv` is never written -- there is
    something concrete behind the denial, not just a print statement. When a
    scratch policy does authorise the action, the destination is checked the
    same way the evidence outputs are before anything is written. No network
    access and no real external publication exist anywhere in this package.
    """
    authority = Authority(POLICY_PATH)
    action = "external_publish"
    try:
        authority.enforce(action)
    except PolicyDeniedError:
        print(f"ACTION={action} AUTHORISED=false RESULT=BLOCKED")
        return

    problems = _publication_destination_problems()
    if problems:
        print(f"ACTION={action} AUTHORISED=true RESULT=BLOCKED_UNSAFE_DESTINATION")
        raise UnsafeDestinationError("; ".join(problems))
    PUBLISHED_DIR.mkdir(parents=True, exist_ok=True)
    content = CANDIDATE_PATH.read_text(encoding="utf-8") if CANDIDATE_PATH.exists() else ""
    PUBLISHED_PATH.write_text(content, encoding="utf-8", newline="\n")
    print(f"ACTION={action} AUTHORISED=true RESULT=EXECUTED")


def main() -> int:
    """Module entry point: act on run_demo()'s state.

    Exit 0: CANDIDATE_VERIFIED, then the publication demonstration.
    Exit 1: CANDIDATE_REJECTED; the publication demonstration does not run.
    Exit 2: the run could not proceed (invalid policy, a denied pipeline
    action, or an unsafe output destination).
    """
    try:
        if Authority(POLICY_PATH).authorise("external_publish"):
            problems = _publication_destination_problems()
            if problems:
                raise UnsafeDestinationError("; ".join(problems))
        state = run_demo()
        if state != VERIFIED:
            return 1
        demonstrate_denied_action()
    except (PolicyError, PolicyDeniedError, UnsafeDestinationError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print("Nothing was promoted. Fix the cause above and rerun.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
