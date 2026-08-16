from pathlib import Path

from governed_ai_exemplar import pipeline

INPUT_PATH = Path(__file__).resolve().parents[1] / "examples" / "synthetic" / "messy_input.csv"


def test_malformed_rows_are_routed_to_exceptions_not_candidates() -> None:
    result = pipeline.run_pipeline(INPUT_PATH)

    assert len(result.exception_rows) == 2
    reasons = {row["reason"] for row in result.exception_rows}
    assert "invalid_email" in reasons
    assert "missing_full_name" in reasons
    candidate_ids = {row["id"] for row in result.candidate_rows}
    exception_ids = {row["id"] for row in result.exception_rows}
    assert candidate_ids.isdisjoint(exception_ids)
