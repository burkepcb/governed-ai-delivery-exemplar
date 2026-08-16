# Agent instructions

## Purpose

This is a public exemplar of a governed AI delivery pattern: bounded work,
an explicit authority gate, deterministic verification, evidence before
promotion, and an outstanding human decision. It is a showcase, not a
production framework — keep it small enough that a reviewer understands it
in a few minutes.

## Read first

- `README.md`
- `work_orders/WO-001_SYNTHETIC_NORMALISATION.md` (the one work order that
  drives this repository's implementation)
- `docs/decisions/0001-public-exemplar-boundary.md`

## Working method

- Start with read-only recon on anything unfamiliar or ambiguous.
- State assumptions explicitly.
- Prefer the smallest reversible change.
- No silent new runtime dependencies, external services, or credentialed
  automation.
- Preserve unrelated work already in the tree; no history rewrites.
- Examples and fixtures must stay synthetic — never adapted from real,
  identifiable, or proprietary data.
- Ask before publishing, deploying, or adding external access of any kind.

## Sharing boundary

- No real personal, employer, client, or student data, ever — synthetic
  only.
- No secrets, tokens, or credentials.
- No production business logic, private datasets, or domain implementation
  copied in from other repositories.
- If provenance is unclear, don't commit it — ask.

## Python conventions

- Python 3.11+, `src/governed_ai_exemplar/` layout, tests under
  `tests/test_*.py`.
- Keep runtime dependencies empty until a task demonstrates a real need.
  Stdlib-first.
- Public behaviour is documented and tested.

## Verification

Run the canonical verifier before claiming any change is complete:

```powershell
powershell -ExecutionPolicy Bypass -File tools\check.ps1
```

or directly, using the clone's own interpreter in isolated mode:

```powershell
.\.venv\Scripts\python.exe -I -m governed_ai_exemplar.verify
```

Both `tools/check.ps1` and `.github/workflows/ci.yml` invoke this same
module — there is exactly one check sequence, not two that can drift apart.
Do not claim completion on a failing check; if a check cannot run, report
the exact command and error.

## Git and review

- Short-lived branches, focused and descriptive commits.
- No direct pushes to `main` when a PR is available.
- PR summaries state what changed, why, how it was verified, and any
  privacy/provenance considerations.

## Definition of done

- Acceptance criteria in the relevant work order are met.
- The canonical verifier passes.
- Docs are updated where behaviour changed.
- Examples remain synthetic.
- Evidence (manifest + verification report) reflects the actual artifacts
  on disk, not a stale prior run.
