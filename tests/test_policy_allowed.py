from pathlib import Path

from governed_ai_exemplar.policy import Authority

POLICY_PATH = Path(__file__).resolve().parents[1] / "policies" / "authority.yaml"


def test_allowed_action_is_authorised() -> None:
    authority = Authority(POLICY_PATH)

    assert authority.authorise("validate") is True
    authority.enforce("validate")
