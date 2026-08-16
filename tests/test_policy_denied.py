from pathlib import Path

import pytest

from governed_ai_exemplar.policy import Authority, PolicyDeniedError

POLICY_PATH = Path(__file__).resolve().parents[1] / "policies" / "authority.yaml"


def test_denied_action_fails_closed() -> None:
    authority = Authority(POLICY_PATH)

    assert authority.authorise("external_publish") is False
    with pytest.raises(PolicyDeniedError):
        authority.enforce("external_publish")
