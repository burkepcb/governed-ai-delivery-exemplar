import pytest

from governed_ai_exemplar import demo


def test_demo_ends_at_candidate_verified_not_approved(isolated_demo: None) -> None:
    state = demo.run_demo()

    assert state == "CANDIDATE_VERIFIED"
    assert state not in {"APPROVED", "PUBLISHED"}


def test_demo_prints_the_acceptance_criteria_stdout_strings(
    isolated_demo: None, capsys: pytest.CaptureFixture[str]
) -> None:
    demo.run_demo()

    out = capsys.readouterr().out
    assert "STATE=CANDIDATE_VERIFIED" in out
    assert "Human decision required" in out
