# Governed AI Delivery Exemplar

AI-assisted work can produce a result faster than a reviewer can check it.
I built this runnable example to show what a reviewer can check before
accepting a result. I set the work order, the permitted actions and the
acceptance criteria, then used AI assistance to build and test the workflow.

From seven synthetic CSV rows, the demo produces **three candidate rows and
two exceptions** (an invalid email and a missing name) after dropping two
duplicates. It writes the candidate, exceptions and a report, with hashes
to help check them. A human reviewer decides whether to accept the result.

Start with the [work order](work_orders/WO-001_SYNTHETIC_NORMALISATION.md)
and inspect the [candidate and exceptions](evidence/WO-001/) or run the
demo below. The [Control Assurance Case Study](https://github.com/burkepcb/control-assurance-case-study)
shows how a static reviewer pack applies the same approach to control
evidence.

## A small paid pilot

I can help design and test a workflow for one recurring task. We agree on a
small input set and acceptance criteria with your reviewer, and choose
checks based on what could go wrong. I build the workflow and return
candidate results, exceptions and a short record of what the reviewer
accepted, corrected or left open.

Where there is a comparable baseline, we would compare total hands-on
time, including review and corrections. We would also record elapsed time
and tool cost where available, keeping setup separate from repeat runs.
The result helps you decide whether to continue, revise the workflow or stop.

## Five-minute demo

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -I -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -I -m governed_ai_exemplar.demo
.\.venv\Scripts\python.exe -I -m governed_ai_exemplar.verify
```

POSIX shell (Linux or macOS):

```sh
python3 -m venv .venv
.venv/bin/python -I -m pip install -e ".[dev]"
.venv/bin/python -I -m governed_ai_exemplar.demo
.venv/bin/python -I -m governed_ai_exemplar.verify
```

Use the virtual environment's interpreter by path. The `-I` flag ignores
`PYTHONPATH` and user site-packages. [The PowerShell check](tools/check.ps1)
and [CI](.github/workflows/ci.yml) use the same isolated verifier command.

Sample output from `demo`:

```text
STATE=CANDIDATE_VERIFIED
Human decision required: promote to APPROVED or reject. Not automated.
ACTION=external_publish AUTHORISED=false RESULT=BLOCKED
```

The demo exits `0` only for `CANDIDATE_VERIFIED`. A rejected candidate (for
example, an input with a header and no data rows) prints
`STATE=CANDIDATE_REJECTED`, the reasons, and a message to correct the input
and rerun. It then exits `1` without running the publication demonstration.
A run blocked by an invalid policy, a denied pipeline action or an unsafe
output location exits `2`.

Running the demo rewrites the four evidence files under `evidence/WO-001/`.
The manifest records the Python version used to produce it.

## Tested environments

The demo and verifier passed in these environments on 4 December 2026.

| Environment | Python | pytest | Ruff |
| --- | --- | --- | --- |
| Windows (build 26200) | 3.12.10 | 9.1.1 | 0.16.3 |
| Ubuntu 24.04.1 LTS (WSL2) | 3.12.3 | 9.2.0 | 0.17.6 |

On Windows the demo reproduced all four committed evidence files byte for
byte. On Ubuntu the only difference was the manifest's recorded Python
version. The [August baseline CI run](https://github.com/burkepcb/governed-ai-delivery-exemplar/actions/runs/32316320308)
passed on Windows with Python 3.11.

## What "verified" means here

The demo reports `CANDIDATE_VERIFIED` after these checks pass.

- the required evidence files are present and their hashes match the manifest
- rerunning the same pipeline reproduces the candidate CSV, exceptions CSV
  and report byte for byte
- the pipeline produced at least one candidate row and recorded the result
  in the manifest

The canonical `verify` command also runs lint and tests and checks the
completed evidence on disk, including the work-order ID, tool details and
recorded `PASS`.

These checks establish consistency and reproducibility within the checkout.
A human reviewer decides whether the result is fit for use and owns any
promotion to `APPROVED` or `PUBLISHED` outside this example.

## What the manifest binds

`evidence/WO-001/manifest.json` records:

- the SHA-256 of the synthetic input, the candidate output, the exceptions
  output and the verification report;
- the work-order ID and the recorded verification result; and
- tool provenance: package name, package version and the Python version
  that produced the run.

The verifier uses the paths set by the implementation to recompute hashes
and regenerate the outputs. If an artefact changes without a matching
manifest update, verification fails.

The manifest covers the four files above. Git history identifies the source
and policy revision for a reviewed checkout. The package and Python
versions in the manifest are descriptive, and the human acceptance decision
is separate.

## Authority: declared actions, checked by the app

`policies/authority.yaml` lists the actions this demo declares. The demo
calls `enforce()` for each one before running that step. An action must be
explicitly allowed and not denied. Anything unlisted is denied by default,
and a malformed policy grants nothing.

This application-level gate covers the actions the demo declares and checks.

The supplied policy denies `external_publish`, `overwrite_approved_source`
and `self_promote_candidate`. A scratch policy can allow a local publication
simulation that copies the verified candidate to the ignored
`published/candidate.csv`. The supplied policy blocks that write.

## Output-location checks

Before writing evidence, the demo checks the candidate, exceptions, report
and manifest destinations. If policy allows the local publication simulation,
the command also checks that destination before writing evidence. A symlink,
junction or existing path of the wrong type fails the check. The checks
assume a trusted local checkout. See [Security](SECURITY.md).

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

## Evaluation and contribution

The example uses synthetic data and the Python standard library. The
canonical verifier also uses Ruff and pytest. See the [boundary
decision](docs/decisions/0001-public-exemplar-boundary.md) for the scope.
For proposed changes, see [Contributing](CONTRIBUTING.md). The
[copyright notice](COPYRIGHT.md) applies.
