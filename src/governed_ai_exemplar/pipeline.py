"""Deterministic CSV validate -> normalise -> deduplicate pipeline."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

REQUIRED_FIELDS = ("id", "full_name", "email", "department")


@dataclass(frozen=True)
class PipelineResult:
    candidate_rows: list[dict[str, str]]
    exception_rows: list[dict[str, str]]


def _is_valid_email(value: str) -> bool:
    """Validate an already-stripped email value against a minimal shape check."""
    if "@" not in value:
        return False
    local, _, domain = value.partition("@")
    if not local or " " in local or " " in domain:
        return False
    return "." in domain and not domain.startswith(".") and not domain.endswith(".")


def read_rows(input_path: Path) -> list[dict[str, str]]:
    with input_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        return list(reader)


def validate(rows: list[dict[str, str]]) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Split rows into valid and exception rows.

    Validation checks the stripped value of each field so that whitespace
    alone never triggers a validation exception -- that is normalise()'s job.
    """
    valid_rows: list[dict[str, str]] = []
    exception_rows: list[dict[str, str]] = []
    for row in rows:
        if None in row:
            # csv.DictReader collects columns beyond the header under the
            # None key as a list, which is structurally malformed input
            # rather than a missing/invalid field -- route it deterministically
            # instead of letting (value or "").strip() crash on that list.
            clean_row = {key: value for key, value in row.items() if key is not None}
            exception_rows.append({**clean_row, "reason": "malformed_row"})
            continue
        stripped = {key: (value or "").strip() for key, value in row.items()}
        reasons = [f"missing_{field}" for field in REQUIRED_FIELDS if not stripped.get(field)]
        email = stripped.get("email", "")
        if email and not _is_valid_email(email):
            reasons.append("invalid_email")
        if reasons:
            exception_rows.append({**row, "reason": ";".join(reasons)})
        else:
            valid_rows.append(row)
    return valid_rows, exception_rows


def normalise(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Strip whitespace on every field and fold email case. Name case is left as-is."""
    return [
        {
            "id": row["id"].strip(),
            "full_name": row["full_name"].strip(),
            "email": row["email"].strip().lower(),
            "department": row["department"].strip(),
        }
        for row in rows
    ]


def deduplicate(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Collapse rows sharing the same (name, email) identity, keeping the first occurrence."""
    seen: set[tuple[str, str]] = set()
    deduplicated: list[dict[str, str]] = []
    for row in rows:
        key = (row["full_name"].lower(), row["email"])
        if key in seen:
            continue
        seen.add(key)
        deduplicated.append(row)
    return deduplicated


def run_pipeline(input_path: Path) -> PipelineResult:
    rows = read_rows(input_path)
    valid_rows, exception_rows = validate(rows)
    candidate_rows = deduplicate(normalise(valid_rows))
    return PipelineResult(candidate_rows=candidate_rows, exception_rows=exception_rows)


def write_rows(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    """Write LF-terminated CSV rows.

    csv.writer defaults to CRLF row terminators, which git then normalises
    to LF on commit (per .gitattributes) -- silently invalidating any
    SHA-256 computed against the pre-commit bytes. Writing LF directly here
    keeps working-tree bytes, committed bytes, and hashed bytes identical.
    """
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
