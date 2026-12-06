"""SHA-256 evidence manifest generation, loading, and integrity checking."""

from __future__ import annotations

import hashlib
import json
import platform
from pathlib import Path
from typing import Any

from governed_ai_exemplar import __version__


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def build_manifest(
    *,
    work_order_id: str,
    root: Path,
    input_path: Path,
    candidate_output_path: Path,
    exceptions_path: Path | None,
    verification_result: str,
    verification_path: Path | None = None,
) -> dict[str, Any]:
    manifest: dict[str, Any] = {
        "work_order_id": work_order_id,
        "input": {
            "path": input_path.relative_to(root).as_posix(),
            "sha256": sha256_of(input_path),
        },
        "candidate_output": {
            "path": candidate_output_path.relative_to(root).as_posix(),
            "sha256": sha256_of(candidate_output_path),
        },
        "verification_result": verification_result,
        "tool": {
            "name": "governed_ai_exemplar",
            "version": __version__,
            "python": platform.python_version(),
        },
    }
    if exceptions_path is not None and exceptions_path.exists():
        manifest["exceptions"] = {
            "path": exceptions_path.relative_to(root).as_posix(),
            "sha256": sha256_of(exceptions_path),
        }
    if verification_path is not None and verification_path.exists():
        manifest["verification"] = {
            "path": verification_path.relative_to(root).as_posix(),
            "sha256": sha256_of(verification_path),
        }
    return manifest


def build_verification_report(
    *,
    work_order_id: str,
    verification_result: str,
    state: str,
    candidate_row_count: int,
    exception_row_count: int,
) -> str:
    """Derive the human-readable verification report text from the evidence
    state, so the report is a deterministic function of the same values the
    manifest records rather than independently trusted prose.

    A verified candidate awaits a human promotion decision. A rejected one is
    not eligible for promotion, so its report says to correct and rerun
    rather than implying that a decision is pending."""
    if state == "CANDIDATE_VERIFIED":
        outcome = [
            f"State: {state}. No automatic promotion to APPROVED or PUBLISHED.",
            "A human decision remains outstanding.",
        ]
    else:
        outcome = [
            f"State: {state}. Not eligible for promotion.",
            "Correct the input or pipeline and rerun the demo.",
        ]
    lines = [
        f"# Verification report - {work_order_id}",
        "",
        f"Result: {verification_result}",
        f"Candidate rows: {candidate_row_count}",
        f"Exception rows: {exception_row_count}",
        "",
        *outcome,
        "",
    ]
    return "\n".join(lines)


def write_manifest(manifest: dict[str, Any], manifest_path: Path) -> None:
    payload = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    manifest_path.write_text(payload, encoding="utf-8", newline="\n")


def load_manifest(manifest_path: Path) -> dict[str, Any]:
    return json.loads(manifest_path.read_text(encoding="utf-8"))
