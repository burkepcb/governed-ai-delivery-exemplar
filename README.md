# Governed AI Delivery Exemplar

## What this demonstrates

A minimal, runnable proof of one delivery pattern: work stays bounded, an
explicit authority policy gates every action, verification is deterministic
and single-source, every artifact carries SHA-256 evidence, and success
never automatically becomes approval. A human decision is always the last
step.

**Related case study:** [Control Assurance Case Study](https://github.com/burkepcb/control-assurance-case-study) applies the same bounded, evidence-first approach to cybersecurity control-evidence review.

## Delivery flow

```text
Intent
  ↓
Bounded Work            (work_orders/WO-001_SYNTHETIC_NORMALISATION.md)
  ↓
Implementation          (src/governed_ai_exemplar/pipeline.py)
  ↓
Authority Gate          (policies/authority.yaml, policy.py)
  ↓
Deterministic Verification  (.venv python -I -m governed_ai_exemplar.verify)
  ↓
Evidence                (evidence/WO-001/manifest.json, verification.md)
  ↓
Human Decision          (CANDIDATE_VERIFIED, not auto-promoted)
```

## Five-minute demo

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -I -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -I -m governed_ai_exemplar.demo
.\.venv\Scripts\python.exe -I -m governed_ai_exemplar.verify
```

The clone's own interpreter is invoked by path rather than via an activated
shell, and `-I` runs it isolated so `PYTHONPATH` and user site-packages are
ignored. A `governed_ai_exemplar` package sitting elsewhere on the ambient
environment therefore cannot shadow this clone's implementation of the
pipeline, the authority gate, or the verifier. `tools/check.ps1` and CI use
the same isolated invocation, and every subprocess the verifier spawns
inherits it.

Sample output from `demo`:

```text
STATE=CANDIDATE_VERIFIED
Human decision required: promote to APPROVED or reject. Not automated.
ACTION=external_publish AUTHORISED=false RESULT=BLOCKED
```

## Fail-closed example

`policies/authority.yaml` denies `external_publish`, `overwrite_approved_source`,
and `self_promote_candidate` outright, and denies by default anything not
explicitly listed as allowed. The demo backs this with a real, reversible,
local-only side effect: if `external_publish` were authorised, it would copy
the verified candidate output to `published/candidate.csv`. Under the
committed policy `enforce()` always raises first, so that file is never
written — there is something concrete behind the denial, not just a print
statement, and no network access or real external publication exists
anywhere in this package:

```text
ACTION=external_publish
AUTHORISED=false
RESULT=BLOCKED
```

## Evidence / SHA-256 explanation

Every pipeline run writes `evidence/WO-001/manifest.json`: the SHA-256 of
the input, the candidate output, any exceptions file, and the human-readable
verification report itself, plus the tool version and verification result.
The verifier recomputes those hashes against the files actually on disk and
against a fresh in-memory pipeline run — if either disagrees with the
manifest, it fails closed. The files it reads are the ones the
implementation declares canonical, never the ones the manifest names: a
manifest path is descriptive evidence, checked for equality with the
canonical path, so it cannot redirect the gate at an untouched copy while
the real artifact is edited. Changing one byte of
any committed evidence artifact, including the verification report, is
enough to fail verification. `CANDIDATE_VERIFIED` itself is derived from
that same check, plus a substantive check that the pipeline produced at
least one candidate row — a run whose rows are all invalid, all-empty, or
missing entirely produces zero candidates and cannot reach
`CANDIDATE_VERIFIED` merely because exceptions or evidence files exist.

## Repository map

```text
src/governed_ai_exemplar/   pipeline, policy, evidence, verify, demo modules
tests/                       unit and integration tests
examples/synthetic/          fabricated input data
work_orders/                 the one work order that drives this repo
policies/                    the authority policy
evidence/WO-001/              generated manifest, artifacts, verification report
docs/decisions/               architecture/boundary decision records
tools/check.ps1               local gate, calls the canonical verifier
.github/workflows/ci.yml      CI, calls the same canonical verifier
```

## Design principles

- Bounded work — one work order, one workflow.
- Explicit authority — every action is checked against a policy, not
  assumed.
- Synthetic inputs — no real or private data anywhere in this repository.
- Deterministic verification — one canonical verifier, not two gates that
  can silently drift apart.
- Fail closed — an unrecognised or denied action is blocked, never
  executed by default.
- Evidence before promotion — SHA-256 manifests exist before any human
  decision is asked for.
- Human accountability — automation stops at `CANDIDATE_VERIFIED`; nothing
  here can approve or publish itself.
- Model/tool agnostic — the pattern doesn't depend on which AI tool
  produced the change.

## Deliberate exclusions

This repository contains no production business logic, no private
datasets, no private or domain-specific production systems, no production
agent orchestration, and no credentials or secrets. It does not name or
expose implementation details of any private repository this pattern was
drawn from. See
[`docs/decisions/0001-public-exemplar-boundary.md`](docs/decisions/0001-public-exemplar-boundary.md).
