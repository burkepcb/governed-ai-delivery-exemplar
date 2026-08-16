import pytest

from governed_ai_exemplar import demo
from governed_ai_exemplar.demo import POLICY_PATH
from governed_ai_exemplar.policy import Authority, PolicyDeniedError


def test_external_publish_is_blocked_at_the_policy_layer() -> None:
    authority = Authority(POLICY_PATH)

    with pytest.raises(PolicyDeniedError):
        authority.enforce("external_publish")

    with pytest.raises(PolicyDeniedError):
        authority.enforce("self_promote_candidate")


def test_denied_publish_leaves_no_local_publication_artifact(
    isolated_demo: None, capsys: pytest.CaptureFixture[str]
) -> None:
    demo.run_demo()
    capsys.readouterr()

    demo.demonstrate_denied_action()

    out = capsys.readouterr().out
    assert "ACTION=external_publish AUTHORISED=false RESULT=BLOCKED" in out
    assert not demo.PUBLISHED_PATH.exists()
