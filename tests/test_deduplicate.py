from governed_ai_exemplar import pipeline


def _row(id_: str, full_name: str, email: str, department: str) -> dict[str, str]:
    return {"id": id_, "full_name": full_name, "email": email, "department": department}


def test_deduplicate_collapses_matching_identity_and_keeps_first() -> None:
    rows = [
        _row("1", "Alice Example", "alice@example.com", "Eng"),
        _row("2", "alice example", "alice@example.com", "Eng"),
        _row("3", "Bob Sample", "bob@example.com", "Sales"),
    ]

    deduplicated = pipeline.deduplicate(rows)

    assert [row["id"] for row in deduplicated] == ["1", "3"]
