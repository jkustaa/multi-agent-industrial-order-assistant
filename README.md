# Multi-Agent Industrial Order Assistant

A local-first multi-agent AI application for processing industrial
purchase orders and quotation requests.

The project explores how specialized AI agents can cooperate with
deterministic business logic, structured databases and human oversight
in an industrial order processing workflow.

## Project Status

Early development. The initial development environment and project
structure are being established.

## Objectives

- Process Finnish and English customer requests.
- Extract structured order information from unstructured documents.
- Match requested products against a product catalog.
- Verify inventory availability and pricing.
- Calculate order totals using deterministic Python functions.
- Retrieve relevant technical documentation and delivery terms.
- Identify missing information and conflicting requirements.
- Require human approval before committing orders.
- Provide traceable agent actions and tool calls.

## Planned Technology Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.12 |
| Agent framework | Strands Agents SDK |
| Local inference | Ollama |
| Language models | Qwen |
| Data validation | Pydantic |
| Relational database | SQLite |
| Backend | FastAPI |
| User interface | Streamlit |
| Testing | Pytest |
| Dependency management | uv |
| Containerization | Docker Compose |

## Planned Agents

- Orchestrator Agent
- Document Agent
- Customer Agent
- Product Agent
- Inventory Agent
- Pricing Agent
- Delivery Agent
- Quality Assurance Agent

## Design Principles

- Local-first execution
- Human-in-the-loop approval
- Deterministic business calculations
- Least-privilege tool access
- Structured input and output validation
- Traceable decisions and tool execution
- Testable and modular architecture

## Scope

This is an independent educational and portfolio project based on
a fictional industrial company.

All customer records, product information and business documents
used in the project will be synthetic.

The initial version is intended to run locally without paid API keys
or cloud infrastructure.
