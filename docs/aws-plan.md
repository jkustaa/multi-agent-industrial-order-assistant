# Optional Amazon Bedrock experiment after v1.0.0

**Status** — Design only. No AWS resources, credentials or paid calls are required for v1.0.0.

## Question

Can a hosted model handle the quality assurance role reliably enough to justify its latency and cost? Start with one role so changes in extraction, retrieval and stock do not obscure the comparison. The first experiment measures tool use and response handling. It cannot establish independent reasoning quality because Python already computes the audit verdict.

## First implementation

1. Keep Ollama as the default. Add an explicit provider choice for the quality assurance role in `workflows/quotation.py`. Use the [Strands BedrockModel provider](https://strandsagents.com/docs/api/python/strands.models.bedrock/index) only when selected. Keep document extraction local because its JSON schema handling currently depends on Ollama.
2. Run an isolated test with fixed synthetic audit fixtures. Send only the role instructions, tool schema and approved synthetic audit fields. Keep source documents, contact details, decision keys, SQLite and embeddings local. Validate the tool call and response in Python. A provider failure must block approval.
3. Test provider selection, timeout, denied access and invalid tool calls offline with a fake provider. Verify the default path works without AWS credentials and makes no AWS requests.
4. Before any paid run, agree on the region, model, input fields, maximum calls, token limits and spending limit. Use temporary credentials and restrict IAM permissions to the selected model and required inference operations. Check [AWS Converse permissions](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html) for streaming versus non-streaming calls. Stop on errors or when the agreed budget would be exceeded.
5. Replay identical clear and review-required fixtures across providers. Record model IDs, region, sample size, median latency, tool-call validity, false approvals, token counts and estimated cost per audited draft. Record no prompt bodies. Report any model differences alongside timing results.

A false approval disqualifies the configuration. The operator and the local transaction remain responsible for order approval and reservation. Hosting the API on AWS would be a separate project decision requiring authentication and durable shared decision state.
