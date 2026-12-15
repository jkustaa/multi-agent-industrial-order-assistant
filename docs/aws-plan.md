# Amazon Bedrock for quotation QA

This integration is local work after v1.0.0. The offline demo exercises the real
[Strands BedrockModel](https://strandsagents.com/docs/api/python/strands.models.bedrock/index)
and Boto3 client. [Botocore Stubber](https://botocore.amazonaws.com/v1/documentation/api/latest/reference/stubber.html)
returns scripted responses before HTTP transport. No hosted inference was run.

## Local modes

| API environment | QA | Other roles |
| --- | --- | --- |
| Unset or `ORDER_QA_PROVIDER=ollama` | Local Ollama | Local Ollama |
| `ORDER_QA_PROVIDER=bedrock-stub` | Strands and simulated Converse | Local Ollama |

Start the API with the chosen setting before opening Streamlit. Compose passes
only the QA selector and local Ollama URL to the API. Use a fresh demo database
for order confirmations. The simulated provider is labelled in the draft and
its audit metadata. To return to Ollama, unset the selector and restart the API.

Run the SDK-only and workflow checks without network access after setup.

```sh
PYTHONPATH=src uv run --locked python -m pytest -q tests/test_bedrock_qa.py tests/test_quotation.py -k bedrock
```

## Request boundary

1. Python computes the audit once. The agent receives a fixed instruction and
   the schema of a single read-only tool, `check_draft`.
2. The first Converse response asks for that tool with no arguments. Strands
   checks the call. The tool exposes only `audit_status` and `issue_count`.
   The full issues, customer, order lines, documents and decision ID stay local.
3. The second response supplies CHECKED or REVIEW. The stub derives this from
   the Python verdict. Its model ID, token counts and timing are synthetic.
   This checks integration plumbing and cannot measure model quality.
4. Python retains the original issues. A model cannot clear them or commit an
   order. An invalid provider or exception fails the workflow before a usable
   decision is created. Human confirmation and SQLite revalidation still apply.

## Hosted adapter is disabled

The native `bedrock` branch requires a separate explicit cost opt-in,
`ORDER_ALLOW_PAID_AWS=yes`, plus `ORDER_BEDROCK_REGION` and `ORDER_BEDROCK_MODEL`.
Leave all three unset for local use. No credentials are bundled. A real request
could incur charges and would require temporary credentials, an approved
tool-capable model and appropriate [Converse permissions](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html).
The hosted constructor was tested with a mock only. IAM, regional availability,
live responses, costs and latency remain unverified. Keep the existing benchmark
on its original Ollama configuration.
