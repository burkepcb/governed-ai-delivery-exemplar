# WO-001 - Synthetic normalisation

## Outcome

A messy synthetic CSV is validated, normalised, deduplicated, and turned
into a candidate output with a SHA-256 evidence manifest, stopping at
`CANDIDATE_VERIFIED` with a human decision explicitly outstanding.

`CANDIDATE_VERIFIED` means the required evidence files match the recorded
hashes, rerunning the same pipeline reproduced the candidate, exceptions
and report byte for byte, and the candidate has at least one row. The
canonical `verify` command also runs lint and tests and checks the completed
evidence. A human reviewer owns promotion.

## Context

This is the single work order that drives this repository's implementation.
It exists to make the governed-delivery pattern concrete and runnable, not
just described in prose.

## In scope

- Reading `examples/synthetic/messy_input.csv`.
- Validating required fields and email shape.
- Normalising whitespace and email case.
- Deduplicating on (name, email) identity.
- Checking every evidence output location before anything is written.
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
      full pipeline, prints `STATE=CANDIDATE_VERIFIED`, and exits `0`.
- [x] The same run prints `ACTION=external_publish AUTHORISED=false
      RESULT=BLOCKED`. The publication demonstration runs only after the
      candidate is verified.
- [x] Input that yields zero candidate rows (for example, header-only)
      prints `STATE=CANDIDATE_REJECTED` and a correct-and-rerun message,
      writes a report saying the candidate is not eligible for promotion,
      and exits nonzero.
- [x] An unsafe evidence output location (a redirect, or a file or
      directory of the wrong kind) stops the run before any write, leaving
      existing bytes unchanged.
- [x] If policy permits the local publication simulation, the command
      checks its destination before writing evidence.
- [x] `evidence/WO-001/manifest.json` and `evidence/WO-001/verification.md`
      exist and reflect the current artifacts.
- [x] `.\.venv\Scripts\python.exe -I -m governed_ai_exemplar.verify` detects
      a tampered artifact as drift and fails closed.
- [x] No code path promotes a candidate to `APPROVED` or `PUBLISHED`
      automatically.

## Authority boundary

Defined in `policies/authority.yaml`, and scoped to the actions the demo
declares and checks with `enforce()` before each step. It is an
application-level gate, not a sandbox. Allowed: read synthetic input,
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

`evidence/WO-001/manifest.json` records the SHA-256 of the input, the
candidate output, the exceptions file and the verification report, plus
the work-order ID, the verification result and descriptive tool provenance
(package name, package version, Python version). It does not hash itself,
the source code, the policy or the runtime. `evidence/WO-001/verification.md`
is the human-readable summary, bound by the manifest hash above and
re-derived from the pipeline result by the canonical verifier.

## Human decision

The demo leaves the decision to promote a `CANDIDATE_VERIFIED` result to
`APPROVED` or `PUBLISHED` with the human reviewer. A rejected run needs
correction and a rerun before that decision.

## Handoff

Changed files: everything under `src/governed_ai_exemplar/`, `tests/`,
`examples/synthetic/`, `policies/`, `evidence/WO-001/`, and this work
order. Verification: canonical verifier passes (lint, tests, evidence
integrity). Limitations: single synthetic dataset, single workflow, and a
Windows-only CI runner and `tools/check.ps1` gate (the README also documents
POSIX quickstart commands). Follow-up: none required for V1.
