"""Canonical verifier: the single check sequence used by tools/check.ps1 and CI.

Historically, a local check script and CI re-implemented the same gate steps
independently, letting them drift apart silently. Here both call this one
module instead, and it additionally detects evidence byte drift: the
committed manifest must match both the on-disk artifacts and a fresh
pipeline run on the synthetic input.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

from governed_ai_exemplar import __version__ as PACKAGE_VERSION
from governed_ai_exemplar import evidence, pipeline

REPO_ROOT = Path(__file__).resolve().parents[2]
WORK_ORDER_ID = "WO-001"
TOOL_NAME = "governed_ai_exemplar"

# The implementation, not the manifest, owns where every governed artifact
# lives. The manifest's own `path` fields are descriptive only: they record
# what a prior run claims to have hashed, and are checked against this
# mapping rather than used to locate anything.
EVIDENCE_RELDIR = f"evidence/{WORK_ORDER_ID}"
CANONICAL_ARTIFACT_PATHS: dict[str, str] = {
    "input": "examples/synthetic/messy_input.csv",
    "candidate_output": f"{EVIDENCE_RELDIR}/candidate_output.csv",
    "exceptions": f"{EVIDENCE_RELDIR}/exceptions.csv",
    "verification": f"{EVIDENCE_RELDIR}/verification.md",
}
REQUIRED_MANIFEST_KEYS = tuple(CANONICAL_ARTIFACT_PATHS)

MANIFEST_RELPATH = f"{EVIDENCE_RELDIR}/manifest.json"
INPUT_PATH = REPO_ROOT / CANONICAL_ARTIFACT_PATHS["input"]
MANIFEST_PATH = REPO_ROOT / MANIFEST_RELPATH
CANDIDATE_FIELDNAMES = ["id", "full_name", "email", "department"]
EXCEPTION_FIELDNAMES = [*CANDIDATE_FIELDNAMES, "reason"]

# platform.python_version() form, e.g. "3.11.9" or "3.13.0rc1". Provenance is
# deliberately descriptive -- it is not pinned to the running interpreter --
# but it must still be a version string rather than arbitrary data.
PYTHON_VERSION_PATTERN = re.compile(r"^\d+\.\d+\.\d+(?:[a-z]+\d+)?$")


def canonical_artifact_path(key: str, root: Path) -> Path:
    """The implementation-defined location of a required artifact.

    Nothing in this module derives an artifact location from the manifest; a
    manifest that points elsewhere is rejected, never followed."""
    return root / CANONICAL_ARTIFACT_PATHS[key]


def _recorded_sha(manifest: dict[str, Any], key: str) -> str | None:
    entry = manifest.get(key)
    if isinstance(entry, dict) and isinstance(entry.get("sha256"), str):
        return entry["sha256"]
    return None


def _declared_path_problems(key: str, entry: Any) -> list[str]:
    """Validate the manifest's descriptive path against the canonical one.

    An absolute path, any `..` traversal, or any other divergence from the
    canonical repo-relative path is a rejection: the manifest must describe
    the artifact this implementation owns, and must not be able to nominate a
    substitute that happens to still carry the original bytes."""
    if not isinstance(entry, dict):
        return [f"{key}: malformed manifest entry"]

    problems: list[str] = []
    if not isinstance(entry.get("sha256"), str):
        problems.append(f"{key}: missing or malformed sha256")

    declared = entry.get("path")
    if not isinstance(declared, str) or not declared:
        problems.append(f"{key}: missing or malformed path")
        return problems

    if PurePosixPath(declared).is_absolute() or PureWindowsPath(declared).is_absolute():
        problems.append(f"{key}: absolute artifact path is not permitted ({declared!r})")
        return problems
    if ".." in PurePosixPath(declared).parts or ".." in PureWindowsPath(declared).parts:
        problems.append(f"{key}: path traversal is not permitted ({declared!r})")
        return problems

    expected = CANONICAL_ARTIFACT_PATHS[key]
    if declared != expected:
        problems.append(
            f"{key}: manifest path {declared!r} is not the canonical artifact path {expected!r}"
        )
    return problems


def _resolves_in_place(path: Path, root: Path, relpath: str) -> bool:
    """True when `path` resolves to exactly `root/relpath`, with no symlink,
    junction, or other redirect on any component below the root."""
    try:
        return path.resolve() == root.resolve() / relpath
    except (OSError, RuntimeError):  # e.g. a link loop
        return False


def _canonical_location_problems(key: str, root: Path) -> tuple[Path | None, list[str]]:
    """Confirm the canonical location resolves to itself inside the root.

    A symlink, junction, or any other redirect standing where the artifact
    should be would otherwise let bytes be served from outside the repository
    while every path string still looked canonical."""
    expected = CANONICAL_ARTIFACT_PATHS[key]
    artifact_path = root / expected
    if not _resolves_in_place(artifact_path, root, expected):
        return None, [f"{key}: canonical artifact path redirects outside its own location"]
    return artifact_path, []


def destination_problems(key: str, path: Path, root: Path, expected_relpath: str) -> list[str]:
    """Reasons an implementation-owned output location is unsafe to write.

    Writers call this before creating anything, so a refused destination
    leaves the tree byte-for-byte as it was. It applies the same rule the
    read side applies -- the location must be the expected repo-relative path
    and must resolve to itself -- plus the shape a writer needs: every
    existing ancestor below the root is a directory and an existing target is
    a regular file.

    The checkout root itself is trusted, and nothing here defends against a
    concurrent local process changing the tree between this check and the
    write; see SECURITY.md."""
    try:
        relpath = path.relative_to(root).as_posix()
    except ValueError:
        return [f"{key}: destination {path} is outside the repository root"]
    if relpath != expected_relpath:
        return [
            f"{key}: destination {relpath!r} is not the implementation-owned path "
            f"{expected_relpath!r}"
        ]
    if not _resolves_in_place(path, root, expected_relpath):
        return [f"{key}: destination {expected_relpath} redirects outside its own location"]

    problems: list[str] = []
    for parent in reversed(path.relative_to(root).parents[:-1]):
        if (root / parent).exists() and not (root / parent).is_dir():
            problems.append(f"{key}: parent {parent.as_posix()} exists but is not a directory")
            return problems
    if path.exists() and not path.is_file():
        problems.append(f"{key}: destination {expected_relpath} exists but is not a regular file")
    return problems


def check_required_artifacts(manifest_path: Path) -> list[str]:
    """Confirm the manifest declares every governed WO-001 artifact key.

    check_manifest_against_disk only checks keys that are present, so a key
    dropped from the manifest -- and its artifact along with it -- would
    otherwise pass unnoticed."""
    manifest = evidence.load_manifest(manifest_path)
    return [
        f"{key}: missing required manifest key"
        for key in REQUIRED_MANIFEST_KEYS
        if manifest.get(key) is None
    ]


def check_work_order_identity(manifest_path: Path) -> list[str]:
    """The manifest's own work_order_id must equal the canonical WO-001
    identity this V1 implementation gates, not merely be present.

    Without this, a manifest could declare any work_order_id -- a wrong id,
    or one carrying newline/control-character injection -- and
    check_pipeline_reproducibility would otherwise be tempted to derive its
    expected report from that unchecked value, letting a poisoned identity
    pass as long as verification.md and its hash were regenerated to match.
    Comparing against the canonical constant here, and using that same
    constant (never the manifest's own field) when deriving the expected
    report, means the identity is independently authoritative."""
    manifest = evidence.load_manifest(manifest_path)
    work_order_id = manifest.get("work_order_id")
    if work_order_id != WORK_ORDER_ID:
        return [f"work_order_id: expected {WORK_ORDER_ID!r}, recorded {work_order_id!r}"]
    return []


def check_tool_provenance(manifest_path: Path) -> list[str]:
    """The manifest's tool block must be present and identify this
    implementation, not merely exist as an arbitrary object.

    check_required_artifacts only guards the four artifact keys; without
    this, tool could be dropped entirely, emptied, or filled with an
    unrelated name/version and nothing would notice. name and version are
    validated against this implementation's own known identity.

    python stays descriptive provenance rather than an exact binding to the
    verifying runtime: pinning it would fail verification whenever CI's
    Python patch version differs from the one evidence was generated under,
    which is exactly the kind of unstable environment coupling this check
    must avoid introducing. It must still be structurally valid, though -- a
    list, mapping, integer, null, empty string, or arbitrary prose is not
    provenance, so only a string in the version form this implementation
    records is accepted."""
    manifest = evidence.load_manifest(manifest_path)
    tool = manifest.get("tool")
    if not isinstance(tool, dict):
        return ["tool: missing or malformed tool provenance block"]
    problems: list[str] = []
    if tool.get("name") != TOOL_NAME:
        problems.append(f"tool.name: expected {TOOL_NAME!r}, recorded {tool.get('name')!r}")
    if tool.get("version") != PACKAGE_VERSION:
        problems.append(
            f"tool.version: expected {PACKAGE_VERSION!r}, recorded {tool.get('version')!r}"
        )
    recorded_python = tool.get("python")
    if not isinstance(recorded_python, str) or not PYTHON_VERSION_PATTERN.match(recorded_python):
        problems.append(
            f"tool.python: expected a Python version string, recorded {recorded_python!r}"
        )
    return problems


def check_manifest_against_disk(manifest_path: Path, root: Path) -> list[str]:
    """Recompute the hash of every governed artifact and compare it to the
    recorded hash. Returns a list of problems; empty means no drift was
    detected.

    The artifact that gets hashed is always the canonical one this module
    defines, never the one the manifest names. The manifest's path is checked
    for equality with the canonical path and otherwise not acted on, so a
    coordinated attack -- edit the canonical artifact, keep a pristine copy
    beside it, and repoint the manifest at the copy -- fails twice: once on
    the path mismatch, and again on the canonical file's hash."""
    manifest = evidence.load_manifest(manifest_path)
    problems: list[str] = []
    for key in REQUIRED_MANIFEST_KEYS:
        entry = manifest.get(key)
        if entry is None:
            continue

        problems += _declared_path_problems(key, entry)
        artifact_path, location_problems = _canonical_location_problems(key, root)
        problems += location_problems
        if artifact_path is None:
            continue

        canonical = CANONICAL_ARTIFACT_PATHS[key]
        if not artifact_path.exists():
            problems.append(f"{key}: missing artifact at {canonical}")
            continue

        recorded_sha = _recorded_sha(manifest, key)
        if recorded_sha is None:
            continue
        if evidence.sha256_of(artifact_path) != recorded_sha:
            problems.append(f"{key}: SHA-256 drift detected at {canonical}")
    return problems


def check_pipeline_reproducibility(
    input_path: Path,
    manifest_path: Path,
    root: Path,
    *,
    expected_verification_result: str | None = None,
) -> list[str]:
    """Regenerate candidate output from the synthetic input in a temporary
    location and confirm it hashes to the value recorded in the manifest.

    exceptions.csv is regenerated and compared the same way: a manifest and
    on-disk exceptions.csv that agree with each other, but disagree with
    what the pipeline actually produces from the committed input, must still
    fail here even though check_manifest_against_disk alone would see no
    drift.

    The verification report is read from its canonical location, never from
    the path the manifest names, and its expected text is derived from the
    freshly regenerated row counts, this module's own canonical
    WORK_ORDER_ID constant, and the verification result. The demo supplies
    the proposed result while its manifest is PENDING. The canonical verifier
    uses the final result recorded in the manifest. The canonical constant
    is used deliberately instead of the manifest's own
    work_order_id field: that field is untrusted input, and deriving
    expected content from it would let a poisoned work_order_id pass as long
    as the report and its hash were regenerated to match."""
    manifest = evidence.load_manifest(manifest_path)
    result = pipeline.run_pipeline(input_path)
    problems: list[str] = []

    with tempfile.TemporaryDirectory() as tmp:
        candidate_path = Path(tmp) / "candidate_output.csv"
        pipeline.write_rows(candidate_path, result.candidate_rows, CANDIDATE_FIELDNAMES)
        actual_sha = evidence.sha256_of(candidate_path)

        exceptions_path = Path(tmp) / "exceptions.csv"
        pipeline.write_rows(exceptions_path, result.exception_rows, EXCEPTION_FIELDNAMES)
        actual_exceptions_sha = evidence.sha256_of(exceptions_path)

    expected_sha = _recorded_sha(manifest, "candidate_output")
    if expected_sha is None:
        problems.append("candidate_output: missing or malformed sha256")
    elif actual_sha != expected_sha:
        problems.append(
            "candidate_output: regenerated pipeline output does not match manifest sha256"
        )

    if manifest.get("exceptions") is not None:
        expected_exceptions_sha = _recorded_sha(manifest, "exceptions")
        if expected_exceptions_sha is None:
            problems.append("exceptions: missing or malformed sha256")
        elif actual_exceptions_sha != expected_exceptions_sha:
            problems.append(
                "exceptions: regenerated pipeline output does not match manifest sha256"
            )

    if manifest.get("verification") is not None:
        canonical = CANONICAL_ARTIFACT_PATHS["verification"]
        report_path, location_problems = _canonical_location_problems("verification", root)
        if report_path is None:
            return problems + location_problems
        if not report_path.exists():
            # check_manifest_against_disk has already recorded this as a
            # missing artifact; report it here too rather than letting the
            # read below raise FileNotFoundError out of the gate.
            problems.append(f"verification: missing artifact at {canonical}")
            return problems
        verification_result = expected_verification_result
        if verification_result is None:
            verification_result = manifest.get("verification_result")
        expected_state = (
            "CANDIDATE_VERIFIED" if verification_result == "PASS" else "CANDIDATE_REJECTED"
        )
        expected_report = evidence.build_verification_report(
            work_order_id=WORK_ORDER_ID,
            verification_result=verification_result,
            state=expected_state,
            candidate_row_count=len(result.candidate_rows),
            exception_row_count=len(result.exception_rows),
        )
        if report_path.read_bytes() != expected_report.encode("utf-8"):
            problems.append("verification: report content does not match derived evidence state")

    return problems


def check_candidate_rows(input_path: Path, manifest_path: Path) -> list[str]:
    """Evidence claiming PASS must be backed by at least one candidate row.

    demo.py refuses to emit CANDIDATE_VERIFIED for a run that produced no
    candidate rows, but a hand-written manifest and report can be made
    internally consistent about a zero-candidate run -- the hashes match and
    the report is derivable from the manifest -- while still claiming PASS.
    The gate therefore enforces that substantive floor independently instead
    of trusting the pack's own account of itself."""
    manifest = evidence.load_manifest(manifest_path)
    if manifest.get("verification_result") != "PASS":
        return []
    result = pipeline.run_pipeline(input_path)
    if not result.candidate_rows:
        return [
            "candidate_output: verification_result is PASS but the pipeline "
            "produced zero candidate rows"
        ]
    return []


def check_verification_result(manifest_path: Path) -> list[str]:
    """Reject evidence that records its own verification as failed.

    The hash and reproducibility checks only prove the manifest matches disk
    and the pipeline -- a manifest that is internally self-consistent but
    whose own verification_result says FAIL must still fail the gate."""
    manifest = evidence.load_manifest(manifest_path)
    result = manifest.get("verification_result")
    if result != "PASS":
        return [f"verification_result: expected PASS, recorded {result!r}"]
    return []


def python_command(args: list[str]) -> list[str]:
    """Build a subprocess command for the interpreter currently running this
    module, in isolated mode.

    sys.executable keeps every spawned step inside the same clone-local
    environment the verifier was launched from, and -I makes that step ignore
    PYTHONPATH and user site-packages -- so a hostile outside package cannot
    shadow `governed_ai_exemplar` (or anything else) in the lint and test
    subprocesses even though the parent process was launched isolated."""
    return [sys.executable, "-I", *args]


def _run(args: list[str]) -> int:
    cmd = python_command(args)
    print(f"$ {' '.join(cmd)}")
    return subprocess.run(cmd, cwd=REPO_ROOT).returncode


def main() -> int:
    if _run(["-m", "ruff", "check", "."]) != 0:
        print("FAIL: lint")
        return 1

    if _run(["-m", "pytest"]) != 0:
        print("FAIL: tests")
        return 1

    # Checked first and short-circuited on: the remaining checks assume the
    # mandatory manifest keys they index into are present.
    problems = check_required_artifacts(MANIFEST_PATH)
    if problems:
        for problem in problems:
            print(f"FAIL: {problem}")
        return 1

    problems = check_manifest_against_disk(MANIFEST_PATH, REPO_ROOT)
    problems += check_work_order_identity(MANIFEST_PATH)
    problems += check_tool_provenance(MANIFEST_PATH)
    problems += check_pipeline_reproducibility(INPUT_PATH, MANIFEST_PATH, REPO_ROOT)
    problems += check_verification_result(MANIFEST_PATH)
    problems += check_candidate_rows(INPUT_PATH, MANIFEST_PATH)
    if problems:
        for problem in problems:
            print(f"FAIL: {problem}")
        return 1

    print("PASS: evidence manifest matches on-disk artifacts and regenerated pipeline output")
    print("OK: all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
