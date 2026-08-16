from pathlib import Path

from governed_ai_exemplar import evidence

ROOT = Path(__file__).resolve().parents[1]


def test_build_manifest_contains_required_keys(tmp_path: Path) -> None:
    input_path = tmp_path / "input.csv"
    candidate_path = tmp_path / "candidate.csv"
    input_path.write_text("id\n1\n", encoding="utf-8", newline="\n")
    candidate_path.write_text("id\n1\n", encoding="utf-8", newline="\n")

    manifest = evidence.build_manifest(
        work_order_id="WO-001",
        root=tmp_path,
        input_path=input_path,
        candidate_output_path=candidate_path,
        exceptions_path=None,
        verification_result="PASS",
    )

    assert manifest["work_order_id"] == "WO-001"
    assert manifest["input"]["sha256"]
    assert manifest["candidate_output"]["sha256"]
    assert manifest["verification_result"] == "PASS"
    assert manifest["tool"]["name"] == "governed_ai_exemplar"
    assert "exceptions" not in manifest
