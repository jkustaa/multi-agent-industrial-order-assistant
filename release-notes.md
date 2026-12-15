# v1.1.0 · Amazon Bedrock integration for quotation QA

The quality assurance agent can now use the Strands `BedrockModel` adapter.
Ollama remains the default. **The local Bedrock demo needs no AWS account,
credentials or paid cloud services.**

## What changed

- Select `ORDER_QA_PROVIDER=bedrock-stub` in the API environment or Docker Compose.
  Streamlit labels simulated QA results. The other roles and embeddings stay on Ollama.
- Strands and Boto3 issue two Converse calls. Botocore Stubber supplies the tool
  request and final answer locally before HTTP transport.
- The QA tool returns only the audit verdict and issue count. Python retains the
  full issues and blocks approval on errors. Human confirmation and transactional
  stock checks still apply.

## Verification and limits

The offline suite covers request privacy, simulated provider errors, stock shortages
and the Streamlit label. The Finnish email integration test uses local Ollama and
simulated Bedrock responses. It checks for two policy citations and an unapproved
EUR 1,952.97 draft.

The hosted adapter is disabled by default. Its configuration was tested with
a mock. No hosted model was invoked, so the results do not measure Amazon
Bedrock latency, cost or model quality.

[Run the local checks](https://github.com/jkustaa/multi-agent-industrial-order-assistant/tree/v1.1.0#amazon-bedrock-qa) · [Integration details](https://github.com/jkustaa/multi-agent-industrial-order-assistant/blob/v1.1.0/docs/aws-plan.md) · [Changes since v1.0.0](https://github.com/jkustaa/multi-agent-industrial-order-assistant/compare/v1.0.0...v1.1.0)
