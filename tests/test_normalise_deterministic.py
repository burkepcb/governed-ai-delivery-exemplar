from governed_ai_exemplar import pipeline


def test_normalise_is_deterministic_and_folds_email_case() -> None:
    rows = [
        {
            "id": "1",
            "full_name": " Alice Example ",
            "email": "Alice@Example.COM",
            "department": " Eng ",
        }
    ]

    first = pipeline.normalise(rows)
    second = pipeline.normalise(rows)

    assert first == second
    assert first[0]["email"] == "alice@example.com"
    assert first[0]["full_name"] == "Alice Example"
    assert first[0]["department"] == "Eng"
