"""Regression tests for fail-closed authority-policy parsing.

The load-bearing case is the misspelled heading: a tolerant reader leaves the
previous section current, so `deneid:` would silently move
`external_publish` into `allowed`. Nothing the reader does not unambiguously
understand may be accepted."""

from __future__ import annotations

from pathlib import Path

import pytest

from governed_ai_exemplar import demo
from governed_ai_exemplar.policy import Authority, PolicyError, load_authority

COMMITTED_POLICY_PATH = Path(__file__).resolve().parents[1] / "policies" / "authority.yaml"

MISSPELLED_HEADING_POLICY = (
    "allowed:\n"
    "  - read_synthetic_input\n"
    "  - validate\n"
    "  - verify\n"
    "deneid:\n"
    "  - external_publish\n"
)

MALFORMED_POLICIES = {
    "misspelled_heading": MISSPELLED_HEADING_POLICY,
    "unknown_heading": "allowed:\n  - verify\npermitted:\n  - external_publish\ndenied:\n",
    "entry_outside_any_section": "- external_publish\nallowed:\n  - verify\ndenied:\n",
    "malformed_action_entry": "allowed:\n  - External Publish!\ndenied:\n",
    "empty_action_entry": "allowed:\n  -\ndenied:\n",
    "inline_list_structure": "allowed: [external_publish]\ndenied: []\n",
    "duplicate_heading": "allowed:\n  - verify\nallowed:\n  - external_publish\ndenied:\n",
    "duplicate_action": "allowed:\n  - verify\n  - verify\ndenied:\n",
    "missing_denied_section": "allowed:\n  - verify\n",
    "missing_allowed_section": "denied:\n  - external_publish\n",
    "empty_policy": "",
    "prose_instead_of_policy": "please allow external_publish\n",
}


def _write_policy(tmp_path: Path, text: str) -> Path:
    policy_path = tmp_path / "authority.yaml"
    policy_path.write_text(text, encoding="utf-8", newline="\n")
    return policy_path


def test_misspelled_denied_heading_is_rejected_not_absorbed_into_allowed(tmp_path: Path) -> None:
    policy_path = _write_policy(tmp_path, MISSPELLED_HEADING_POLICY)

    with pytest.raises(PolicyError) as loaded:
        load_authority(policy_path)
    assert "deneid:" in str(loaded.value)

    # No Authority object comes into existence, so there is nothing that
    # could authorise external_publish against this policy.
    with pytest.raises(PolicyError):
        Authority(policy_path)


@pytest.mark.parametrize("name", sorted(MALFORMED_POLICIES))
def test_malformed_policy_structures_are_rejected(tmp_path: Path, name: str) -> None:
    policy_path = _write_policy(tmp_path, MALFORMED_POLICIES[name])

    with pytest.raises(PolicyError):
        Authority(policy_path)


def test_unreadable_policy_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(PolicyError):
        Authority(tmp_path / "does_not_exist.yaml")


def test_malformed_policy_leaves_the_publish_side_effect_blocked(isolated_demo: None) -> None:
    """The consequential end of the gate: with an invalid policy, the real
    local publish side effect must not happen. enforce() is never reached
    because the Authority cannot be constructed at all."""
    demo.run_demo()
    demo.POLICY_PATH.write_text(MISSPELLED_HEADING_POLICY, encoding="utf-8", newline="\n")

    with pytest.raises(PolicyError):
        demo.demonstrate_denied_action()

    assert not demo.PUBLISHED_PATH.exists()
    assert not demo.PUBLISHED_DIR.exists()


def test_malformed_policy_blocks_the_pipeline_itself(isolated_demo: None) -> None:
    demo.POLICY_PATH.write_text(MISSPELLED_HEADING_POLICY, encoding="utf-8", newline="\n")

    with pytest.raises(PolicyError):
        demo.run_demo()


def test_committed_policy_still_parses_and_denies_the_unknown() -> None:
    allowed, denied = load_authority(COMMITTED_POLICY_PATH)

    assert "verify" in allowed
    assert "external_publish" in denied

    authority = Authority(COMMITTED_POLICY_PATH)
    assert authority.authorise("verify") is True
    assert authority.authorise("external_publish") is False
    assert authority.authorise("never_heard_of_this_action") is False


def test_module_rejects_non_utf8_policy_before_writes(
    isolated_demo: None, capsys: pytest.CaptureFixture[str]
) -> None:
    demo.POLICY_PATH.write_bytes(b"\xff")

    assert demo.main() == 2
    assert "POLICY_UNREADABLE" in capsys.readouterr().err
    assert not demo.EVIDENCE_DIR.exists()
    assert not demo.PUBLISHED_DIR.exists()
