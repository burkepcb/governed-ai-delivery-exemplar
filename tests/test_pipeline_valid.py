from pathlib import Path

from governed_ai_exemplar import pipeline

INPUT_PATH = Path(__file__).resolve().parents[1] / "examples" / "synthetic" / "messy_input.csv"


def test_valid_synthetic_pipeline_produces_clean_candidates() -> None:
    result = pipeline.run_pipeline(INPUT_PATH)

    assert len(result.candidate_rows) == 3
    for row in result.candidate_rows:
        for value in row.values():
            assert value == value.strip()
