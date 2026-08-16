"""Repository-wide model/vendor neutrality scan.

The pattern this repository demonstrates is deliberately independent of which
AI tool produced a change, so non-operational model and vendor branding must
not appear in tracked content, tracked paths, or reachable commit history.

The forbidden terms are assembled from fragments so this scanner does not
match itself."""

from __future__ import annotations

import subprocess

import pytest

from governed_ai_exemplar import verify

REPO_ROOT = verify.REPO_ROOT

_TERM_FRAGMENTS = (
    ("Cla", "ude"),
    ("Anthro", "pic"),
    ("Co", "dex"),
    ("Open", "AI"),
    ("Chat", "GPT"),
    ("Generated", " by"),
    ("Co-Authored", "-By"),
)
FORBIDDEN_TERMS = tuple("".join(parts) for parts in _TERM_FRAGMENTS)

# The agent-instruction import shim is operational tooling configuration, not
# published branding: its filename is fixed by the tool that reads it, and its
# body carries no model or vendor reference of its own.
JUSTIFIED_PATHS = frozenset({"".join(("CLA", "UDE", ".md"))})


def _git(*args: str) -> str:
    try:
        completed = subprocess.run(
            ["git", *args],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError) as exc:  # pragma: no cover - env dependent
        pytest.skip(f"git unavailable for the neutrality scan: {exc}")
    return completed.stdout


def _hits(text: str) -> list[str]:
    lowered = text.lower()
    return [term for term in FORBIDDEN_TERMS if term.lower() in lowered]


def _tracked_paths() -> list[str]:
    return [line for line in _git("ls-files").splitlines() if line]


def test_tracked_file_contents_are_vendor_neutral() -> None:
    offenders = {}
    for relpath in _tracked_paths():
        text = (REPO_ROOT / relpath).read_text(encoding="utf-8", errors="ignore")
        hits = _hits(text)
        if hits:
            offenders[relpath] = hits

    assert offenders == {}


def test_tracked_paths_are_vendor_neutral_apart_from_the_operational_shim() -> None:
    offenders = {
        relpath: _hits(relpath)
        for relpath in _tracked_paths()
        if _hits(relpath) and relpath not in JUSTIFIED_PATHS
    }

    assert offenders == {}


def test_reachable_commit_history_is_vendor_neutral() -> None:
    """History is public surface too: trailers and subjects naming a model or
    vendor would outlive any tracked-content cleanup."""
    log = _git("log", "--all", "--format=%H%n%an%n%ae%n%cn%n%ce%n%B")

    assert _hits(log) == []
