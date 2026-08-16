# WO-001 - Synthetic normalisation

## Outcome

A messy synthetic CSV is validated, normalised, deduplicated, and turned
into a candidate output with a SHA-256 evidence manifest, stopping at
`CANDIDATE_VERIFIED` with a human decision explicitly outstanding.

## Context

This is the single work order that drives this repository's implementation.
It exists to make the governed-delivery pattern concrete and runnable, not
just described in prose.

## In scope

- Reading `examples/synthetic/messy_input.csv`.
- Validating required fields and email shape.
- Normalising whitespace and email case.
- Deduplicating on (name, email) identity.
- Writing candidate and exception CSVs to `evidence/WO-001/`.
- Writing a SHA-256 evidence manifest and a verification report.
- Demonstrating a denied action (`external_publish`) failing closed.

## Out of scope

- Any real or private data.
- Any network access or AI/API dependency.
- Any real external or network publish path. (The demo's `external_publish`
  action is a gated, local-only, gitignored publication simulation used to
  prove the authority gate controls a real side effect — see `SECURITY.md`.)
- Automatic promotion from `CANDIDATE_VERIFIED` to `APPROVED` or
  `PUBLISHED`.

## Acceptance criteria

- [x] `.\.venv\Scripts\python.exe -I -m governed_ai_exemplar.demo` runs the
      full pipeline and prints `STATE=CANDIDATE_VERIFIED`.
- [x] The same run prints `ACTION=external_publish AUTHORISED=false
      RESULT=BLOCKED`.
- [x] `evidence/WO-001/manifest.json` and `evidence/WO-001/verification.md`
      exist and reflect the current artifacts.
- [x] `.\.venv\Scripts\python.exe -I -m governed_ai_exemplar.verify` detects
      a tampered artifact as drift and fails closed.
- [x] No code path promotes a candidate to `APPROVED` or `PUBLISHED`
      automatically.

## Authority boundary

Defined in `policies/authority.yaml`. Allowed: read synthetic input,
validate, normalise, deduplicate, generate candidate artifacts, verify,
generate evidence. Denied: external publish, overwrite approved source,
self-promote candidate to approved/final. Denied actions, and any action
absent from the policy entirely, fail closed.

## Provenance and sharing

Input data is fabricated for this work order; see
`examples/synthetic/README.md`. No real or private data, no credentials,
no domain implementation from any other repository.

## Verification

```powershell
.\.venv\Scripts\python.exe -I -m governed_ai_exemplar.verify
```

or via the canonical local gate:

```powershell
powershell -ExecutionPolicy Bypass -File tools\check.ps1
```

## Evidence

`evidence/WO-001/manifest.json` (SHA-256 of the input, the candidate
output, the exceptions file, and the verification report itself, plus tool
version and verification result) and `evidence/WO-001/verification.md`
(human-readable summary, bound by the manifest hash above and re-derived
from the pipeline result by the canonical verifier).

## Human decision

Automated execution stops at `CANDIDATE_VERIFIED`. Promotion to `APPROVED`
or `PUBLISHED` is a human decision made outside this codebase; nothing here
performs it automatically.

## Handoff

Changed files: everything under `src/governed_ai_exemplar/`, `tests/`,
`examples/synthetic/`, `policies/`, `evidence/WO-001/`, and this work
order. Verification: canonical verifier passes (lint, tests, evidence
integrity). Limitations: single synthetic dataset, single workflow, no
cross-platform shell equivalents (Windows-first, matching the historical
shell). Follow-up: none required for V1.
