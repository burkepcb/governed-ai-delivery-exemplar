from pathlib import Path

from governed_ai_exemplar import pipeline


def test_extra_column_row_routes_to_exceptions_instead_of_crashing(tmp_path: Path) -> None:
    input_path = tmp_path / "malformed.csv"
    input_path.write_text(
        "id,full_name,email,department\n"
        "1,Alice Example,alice@example.com,Engineering,unexpected_extra_column\n"
        "2,Bob Sample,bob@example.com,Sales\n",
        encoding="utf-8",
        newline="\n",
    )

    result = pipeline.run_pipeline(input_path)

    assert len(result.candidate_rows) == 1
    assert result.candidate_rows[0]["id"] == "2"
    assert len(result.exception_rows) == 1
    assert result.exception_rows[0]["id"] == "1"
    assert result.exception_rows[0]["reason"] == "malformed_row"
