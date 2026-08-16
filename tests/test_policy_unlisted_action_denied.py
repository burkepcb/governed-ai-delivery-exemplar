from pathlib import Path

import pytest

from governed_ai_exemplar.policy import Authority, PolicyDeniedError

POLICY_PATH = Path(__file__).resolve().parents[1] / "policies" / "authority.yaml"


def test_action_absent_from_policy_is_denied_by_default() -> None:
    authority = Authority(POLICY_PATH)

    assert authority.authorise("do_something_unforeseen") is False
    with pytest.raises(PolicyDeniedError):
        authority.enforce("do_something_unforeseen")
