"""Bedrock Converse for the QA role. Offline mode uses no AWS credentials."""

from contextlib import contextmanager
from os import getenv

import boto3
from botocore.config import Config
from botocore.stub import Stubber
from strands.models.bedrock import BedrockModel

OFFLINE_MODEL = "amazon.nova-lite-v1:0"


def summary(audit):
    """Allow only a verified verdict and count across the model boundary."""
    count = len(audit["issues"])
    status = "REVIEW_REQUIRED" if count else "CLEAR"
    if audit["audit_status"] != status or audit["issue_count"] != count:
        raise ValueError("Inconsistent QA result")
    return {"audit_status": status, "issue_count": count}


def response(block, stop):
    return {
        "output": {"message": {"role": "assistant", "content": [block]}},
        "stopReason": stop,
        "usage": {"inputTokens": 1, "outputTokens": 1, "totalTokens": 2},
        "metrics": {"latencyMs": 0},
    }


@contextmanager
def qa_model(provider, verdict):
    options = dict(streaming=False, temperature=0.0, max_tokens=120)
    if provider == "bedrock":
        region = getenv("ORDER_BEDROCK_REGION")
        model_id = getenv("ORDER_BEDROCK_MODEL")
        if getenv("ORDER_ALLOW_PAID_AWS") != "yes" or not region or not model_id:
            raise ValueError("Live Bedrock requires explicit authorization, region and model")
        yield BedrockModel(
            region_name=region,
            model_id=model_id,
            boto_client_config=Config(
                connect_timeout=5, read_timeout=45, retries={"total_max_attempts": 1}
            ),
            **options,
        )
        return
    if provider != "bedrock-stub":
        raise ValueError("Unknown QA provider")

    session = boto3.Session(
        aws_access_key_id="offline", aws_secret_access_key="offline", region_name="eu-west-1"
    )
    model = BedrockModel(
        boto_session=session,
        model_id=OFFLINE_MODEL,
        endpoint_url="http://127.0.0.1:1",
        boto_client_config=Config(proxies={}),
        **options,
    )
    call = {"toolUse": {"name": "check_draft", "toolUseId": "qa-1", "input": {}}}
    answer = "CHECKED" if verdict == "CLEAR" else "REVIEW"
    with Stubber(model.client) as stub:
        stub.add_response("converse", response(call, "tool_use"))
        stub.add_response("converse", response({"text": answer}, "end_turn"))
        yield model
        stub.assert_no_pending_responses()
