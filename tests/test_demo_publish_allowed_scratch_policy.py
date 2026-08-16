import pytest

from governed_ai_exemplar import demo


def test_permissive_scratch_policy_allows_the_local_publish_side_effect(
    isolated_demo: None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Prove the gate is policy-driven, not decorative: an explicitly
    permissive scratch policy (never the committed default) makes the real
    local side effect occur. No network access; the artifact is local and
    reversible."""
    demo.run_demo()
    capsys.readouterr()

    permissive_policy = demo.POLICY_PATH.parent / "authority_permissive.yaml"
    permissive_policy.write_text(
        "allowed:\n  - external_publish\ndenied:\n", encoding="utf-8", newline="\n"
    )
    monkeypatch.setattr(demo, "POLICY_PATH", permissive_policy)

    demo.demonstrate_denied_action()

    out = capsys.readouterr().out
    assert "ACTION=external_publish AUTHORISED=true RESULT=EXECUTED" in out
    assert demo.PUBLISHED_PATH.exists()
    assert demo.PUBLISHED_PATH.read_text(encoding="utf-8") == demo.CANDIDATE_PATH.read_text(
        encoding="utf-8"
    )
