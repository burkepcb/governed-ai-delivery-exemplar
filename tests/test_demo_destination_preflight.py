"""Regression tests for output-destination preflight (R02).

Every implementation-owned output location is checked before anything is
written. A failed preflight must leave the tree exactly as it was: no new
files or directories, and the existing bytes unchanged -- including anything
outside the checkout that a redirect would have pointed at."""

from __future__ import annotations

import os
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest

from governed_ai_exemplar import demo, verify


def _snapshot(*roots: Path) -> dict[str, tuple[object, ...]]:
    snapshot: dict[str, tuple[object, ...]] = {}
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            for name in [*dirnames, *filenames]:
                path = Path(dirpath) / name
                try:
                    snapshot[str(path)] = ("link", os.readlink(path))
                    continue
                except (OSError, ValueError):
                    pass
                if path.is_dir():
                    snapshot[str(path)] = ("dir",)
                else:
                    snapshot[str(path)] = ("file", path.read_bytes())
    return snapshot


def _link_directory(link: Path, target: Path) -> None:
    """Directory symlink, or a junction where Windows refuses symlinks."""
    try:
        link.symlink_to(target, target_is_directory=True)
        return
    except (OSError, NotImplementedError) as exc:
        if os.name != "nt":  # pragma: no cover - platform dependent
            pytest.skip(f"directory symlink unavailable: {exc}")
    import _winapi  # pragma: no cover - Windows only

    _winapi.CreateJunction(str(target), str(link))


def _report_is_a_directory(outside: Path) -> None:
    demo.VERIFICATION_PATH.unlink()
    demo.VERIFICATION_PATH.mkdir()
    (demo.VERIFICATION_PATH / "keep.txt").write_text("existing\n", encoding="utf-8")


def _manifest_is_a_directory(outside: Path) -> None:
    demo.MANIFEST_PATH.unlink()
    demo.MANIFEST_PATH.mkdir()


def _evidence_parent_is_a_file(outside: Path) -> None:
    shutil.rmtree(demo.REPO_ROOT / "evidence")
    (demo.REPO_ROOT / "evidence").write_text("not a directory\n", encoding="utf-8")


def _evidence_dir_redirects_outside(outside: Path) -> None:
    for path in demo.EVIDENCE_DIR.iterdir():
        shutil.copy(path, outside / path.name)
    shutil.rmtree(demo.EVIDENCE_DIR)
    _link_directory(demo.EVIDENCE_DIR, outside)


def _candidate_file_redirects_outside(outside: Path) -> None:
    target = outside / "candidate_output.csv"
    shutil.copy(demo.CANDIDATE_PATH, target)
    demo.CANDIDATE_PATH.unlink()
    try:
        demo.CANDIDATE_PATH.symlink_to(target)
    except (OSError, NotImplementedError) as exc:  # pragma: no cover - platform dependent
        pytest.skip(f"file symlink unavailable: {exc}")


SABOTAGE: dict[str, Callable[[Path], None]] = {
    "report_is_a_directory": _report_is_a_directory,
    "manifest_is_a_directory": _manifest_is_a_directory,
    "evidence_parent_is_a_file": _evidence_parent_is_a_file,
    "evidence_dir_redirects_outside": _evidence_dir_redirects_outside,
    "candidate_file_redirects_outside": _candidate_file_redirects_outside,
}


@pytest.mark.parametrize("name", sorted(SABOTAGE))
def test_failed_preflight_writes_nothing_and_preserves_bytes(
    isolated_demo: None,
    tmp_path_factory: pytest.TempPathFactory,
    capsys: pytest.CaptureFixture[str],
    name: str,
) -> None:
    demo.run_demo()  # existing evidence whose bytes must survive
    outside = tmp_path_factory.mktemp("outside")
    SABOTAGE[name](outside)
    before = _snapshot(demo.REPO_ROOT, outside)
    capsys.readouterr()

    assert demo.preflight_evidence_destinations() != []
    with pytest.raises(demo.UnsafeDestinationError):
        demo.run_demo()
    assert _snapshot(demo.REPO_ROOT, outside) == before

    assert demo.main() == 2
    assert "ERROR:" in capsys.readouterr().err
    assert _snapshot(demo.REPO_ROOT, outside) == before


def test_preflight_passes_on_a_fresh_scratch_tree(isolated_demo: None) -> None:
    assert demo.preflight_evidence_destinations() == []


def test_destination_must_be_the_implementation_owned_path(tmp_path: Path) -> None:
    problems = verify.destination_problems(
        "candidate_output",
        tmp_path / "evidence" / "WO-001" / "elsewhere.csv",
        tmp_path,
        verify.CANONICAL_ARTIFACT_PATHS["candidate_output"],
    )
    assert any("not the implementation-owned path" in problem for problem in problems)

    outside = verify.destination_problems(
        "candidate_output",
        tmp_path.parent / "candidate_output.csv",
        tmp_path,
        verify.CANONICAL_ARTIFACT_PATHS["candidate_output"],
    )
    assert any("outside the repository root" in problem for problem in outside)


def test_permitted_publication_checks_its_destination_first(
    isolated_demo: None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    demo.run_demo()
    permissive_policy = demo.POLICY_PATH.parent / "authority_permissive.yaml"
    permissive_policy.write_text(
        "allowed:\n  - external_publish\ndenied:\n", encoding="utf-8", newline="\n"
    )
    monkeypatch.setattr(demo, "POLICY_PATH", permissive_policy)
    demo.PUBLISHED_DIR.write_text("existing bytes\n", encoding="utf-8")
    before = _snapshot(demo.REPO_ROOT)
    capsys.readouterr()

    with pytest.raises(demo.UnsafeDestinationError):
        demo.demonstrate_denied_action()

    assert "RESULT=BLOCKED_UNSAFE_DESTINATION" in capsys.readouterr().out
    assert _snapshot(demo.REPO_ROOT) == before


def test_entry_point_preflights_allowed_publication_before_evidence_writes(
    isolated_demo: None, capsys: pytest.CaptureFixture[str]
) -> None:
    demo.run_demo()
    policy = demo.POLICY_PATH.read_text(encoding="utf-8")
    policy = policy.replace("  - external_publish\n", "")
    demo.POLICY_PATH.write_text(
        policy.replace("allowed:\n", "allowed:\n  - external_publish\n"),
        encoding="utf-8",
        newline="\n",
    )
    demo.MANIFEST_PATH.write_bytes(b"existing manifest bytes\n")
    demo.PUBLISHED_DIR.write_bytes(b"existing publication parent bytes\n")
    before = _snapshot(demo.REPO_ROOT)
    capsys.readouterr()

    assert demo.main() == 2
    captured = capsys.readouterr()
    assert "published: parent published exists but is not a directory" in captured.err
    assert "STATE=" not in captured.out
    assert _snapshot(demo.REPO_ROOT) == before
