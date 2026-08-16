# Contributing

## Workflow

1. Create a short-lived branch from `main`.
2. Create a virtual environment and install the project in editable mode:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -I -m pip install --upgrade pip
   .\.venv\Scripts\python.exe -I -m pip install -e ".[dev]"
   ```

   The clone's interpreter is invoked by path and run with `-I`, so
   `PYTHONPATH` and user site-packages cannot shadow this clone's
   implementation on any supported path.
3. Make a focused, reversible change.
4. Run the canonical verifier before opening a PR:
   ```powershell
   powershell -ExecutionPolicy Bypass -File tools\check.ps1
   ```
5. Open a PR against `main`.

## Pull request content

State, briefly:

- Purpose and scope of the change.
- Design choices, if any were non-obvious.
- Verification: confirm `tools\check.ps1` passed.
- Privacy/provenance: confirm no real data, credentials, or private-domain
  content was introduced (see `SECURITY.md` and
  `docs/decisions/0001-public-exemplar-boundary.md`).
- Any deferred follow-up.

## Code review priorities

In order: (1) disclosure/provenance, (2) correctness and safety, (3) missing
tests or misleading docs, (4) unnecessary complexity or dependencies.
Formatting is enforced by `ruff` via the canonical verifier, not by review
comments.
