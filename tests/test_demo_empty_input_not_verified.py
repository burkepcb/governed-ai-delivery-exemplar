import shutil
from pathlib import Path

import pytest

from governed_ai_exemplar import demo, evidence


@pytest.fixture()
def isolated_demo_empty_input(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Same scratch layout as isolated_demo, but with a header-only,
    zero-data-row input -- the degenerate case that previously still reached
    CANDIDATE_VERIFIED merely because the evidence files existed."""
    input_dir = tmp_path / "examples" / "synthetic"
    input_dir.mkdir(parents=True)
    input_path = input_dir / "messy_input.csv"
    input_path.write_text("id,full_name,email,department\n", encoding="utf-8", newline="\n")

    policies_dir = tmp_path / "policies"
    policies_dir.mkdir()
    policy_path = policies_dir / "authority.yaml"
    shutil.copy(demo.POLICY_PATH, policy_path)

    evidence_dir = tmp_path / "evidence" / demo.WORK_ORDER_ID

    monkeypatch.setattr(demo, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(demo, "INPUT_PATH", input_path)
    monkeypatch.setattr(demo, "POLICY_PATH", policy_path)
    monkeypatch.setattr(demo, "EVIDENCE_DIR", evidence_dir)
    monkeypatch.setattr(demo, "CANDIDATE_PATH", evidence_dir / "candidate_output.csv")
    monkeypatch.setattr(demo, "EXCEPTIONS_PATH", evidence_dir / "exceptions.csv")
    monkeypatch.setattr(demo, "MANIFEST_PATH", evidence_dir / "manifest.json")
    monkeypatch.setattr(demo, "VERIFICATION_PATH", evidence_dir / "verification.md")


def test_empty_input_does_not_reach_candidate_verified(isolated_demo_empty_input: None) -> None:
    state = demo.run_demo()

    assert state == "CANDIDATE_REJECTED"

    manifest = evidence.load_manifest(demo.MANIFEST_PATH)
    assert manifest["verification_result"] == "FAIL"

    report = demo.VERIFICATION_PATH.read_text(encoding="utf-8")
    assert "Result: FAIL" in report
    assert "State: CANDIDATE_REJECTED" in report
    assert "CANDIDATE_VERIFIED" not in report
