import json
from unittest.mock import Mock

import pytest
from botocore.client import BaseClient
from botocore.httpsession import URLLib3Session

from order_assistant.agents import bedrock_qa
from order_assistant.workflows import quotation


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def block(*args, **kwargs):
        pytest.fail("Unexpected HTTP transport")

    monkeypatch.setattr(URLLib3Session, "send", block)
    monkeypatch.setenv("ORDER_QA_PROVIDER", "bedrock-stub")
    monkeypatch.delenv("ORDER_ALLOW_PAID_AWS", raising=False)


@pytest.mark.parametrize(
    ("status", "issues", "answer"),
    [
        ("CLEAR", [], "CHECKED"),
        ("REVIEW_REQUIRED", ["private request"], "REVIEW"),
    ],
)
def test_converse_round_trip(monkeypatch, status, issues, answer):
    calls = []
    original = BaseClient._make_api_call

    def capture(self, operation, params):
        calls.append((operation, json.dumps(params)))
        return original(self, operation, params)

    monkeypatch.setattr(BaseClient, "_make_api_call", capture)
    audit = dict(
        audit_status=status, issues=issues, issue_count=len(issues), email="private@example.com"
    )
    action = Mock(return_value=audit)
    trace = []
    assert quotation.specialist("quality_assurance", action, trace) == audit
    action.assert_called_once_with()
    assert [op for op, _ in calls] == ["Converse", "Converse"]
    assert all("private" not in request for _, request in calls)
    assert status in calls[-1][1] and "issue_count" in calls[-1][1]
    assert trace[0]["advisory"] == answer
    assert trace[0]["provider"] == "bedrock-stub"


@pytest.mark.parametrize("provider", ["bedrock", "typo"])
def test_no_implicit_cloud(provider, monkeypatch):
    factory = Mock()
    monkeypatch.setattr(bedrock_qa, "BedrockModel", factory)
    with pytest.raises(ValueError), bedrock_qa.qa_model(provider, "CLEAR"):
        pytest.fail("Unexpected model")
    factory.assert_not_called()


def test_default_and_other_roles_use_local_model(monkeypatch):
    local = Mock()
    monkeypatch.setattr(quotation, "execute_specialist", local)
    action = Mock()
    quotation.specialist("product", action, [])
    local.assert_called_once_with("product", action, [])
    monkeypatch.delenv("ORDER_QA_PROVIDER")
    quotation.specialist("quality_assurance", action, [])
    local.assert_called_with("quality_assurance", action, [])


def test_inconsistent_audit_is_rejected():
    with pytest.raises(ValueError):
        bedrock_qa.summary(dict(audit_status="CLEAR", issues=["problem"], issue_count=1))


def test_live_configuration_without_network(monkeypatch):
    factory = Mock()
    monkeypatch.setattr(bedrock_qa, "BedrockModel", factory)
    monkeypatch.setenv("ORDER_ALLOW_PAID_AWS", "yes")
    monkeypatch.setenv("ORDER_BEDROCK_REGION", "eu-west-1")
    monkeypatch.setenv("ORDER_BEDROCK_MODEL", "test-model")
    with bedrock_qa.qa_model("bedrock", "CLEAR") as model:
        assert model is factory.return_value
    assert factory.call_args.kwargs["model_id"] == "test-model"
    assert factory.call_args.kwargs["streaming"] is False


def test_probe_needs_both_gates(monkeypatch):
    from scripts.claude_probe import probe

    assert probe() == {"live": False, "calls": 2, "correct": True}
    with pytest.raises(ValueError):
        probe(True)
    monkeypatch.setenv("ORDER_ALLOW_PAID_AWS", "yes")
    monkeypatch.setenv("ORDER_BEDROCK_MODEL", "unrelated")
    with pytest.raises(ValueError):
        probe(True)
