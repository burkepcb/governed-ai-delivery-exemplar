from pathlib import Path

from governed_ai_exemplar import pipeline


def test_write_rows_emits_no_cr_bytes(tmp_path: Path) -> None:
    """csv.writer defaults to CRLF row terminators; write_rows must emit LF
    only so working-tree, committed, and hashed bytes stay identical (this
    already broke once -- see the amended root commit)."""
    output_path = tmp_path / "output.csv"
    rows = [
        {
            "id": "1",
            "full_name": "Alice Example",
            "email": "alice@example.com",
            "department": "Engineering",
        }
    ]

    pipeline.write_rows(output_path, rows, ["id", "full_name", "email", "department"])

    assert b"\r" not in output_path.read_bytes()
