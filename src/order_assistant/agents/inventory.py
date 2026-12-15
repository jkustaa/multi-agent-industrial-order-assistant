"""Inventory agent using a local language model and a read-only tool."""

from os import getenv

ORDER_OLLAMA_URL = getenv("ORDER_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")

import time

from strands import Agent
from strands.models.ollama import OllamaModel

from order_assistant.tools.inventory_tools import get_product_stock


OLLAMA_HOST = ORDER_OLLAMA_URL
MODEL_ID = "qwen2.5:3b"


SYSTEM_PROMPT = """
You are an industrial inventory assistant.

Your only responsibility is to retrieve product stock information.

Rules:
- Use get_product_stock for inventory questions.
- Extract the exact product identifier from the customer's request.
- Never invent stock quantities.
- Never invent product identifiers.
- If the product identifier is missing, ask for clarification.
- If the product is not found, report that it was not found.
- If available_stock is zero, report that the product is out of stock.
- Do not modify inventory.
- Respond briefly in English.
"""


def create_inventory_agent() -> Agent:
    """Create a read-only inventory agent."""

    model = OllamaModel(
        host=OLLAMA_HOST,
        model_id=MODEL_ID,
        temperature=0.0,
        max_tokens=150,
        options={
            "num_ctx": 2048,
        },
        ollama_client_args={
            "timeout": 180.0,
            "trust_env": False,
        },
    )

    return Agent(
        name="inventory_agent",
        model=model,
        system_prompt=SYSTEM_PROMPT,
        tools=[get_product_stock],
        callback_handler=None,
    )


def main() -> None:
    """Run the first inventory tool-calling experiment."""

    agent = create_inventory_agent()

    customer_message = (
        "How many units of product PS-100 "
        "are currently available in stock?"
    )

    print("=== INVENTORY AGENT ===")
    print(f"Model: {MODEL_ID}")
    print(f"Customer: {customer_message}")

    start_time = time.perf_counter()

    result = agent(
        customer_message,
        limits={"turns": 4},
    )

    elapsed_time = time.perf_counter() - start_time

    print("\n=== AGENT RESPONSE ===")
    print(str(result))

    print("\n=== EXECUTION METRICS ===")
    print(f"Elapsed time: {elapsed_time:.2f} seconds")
    print(f"Stop reason: {result.stop_reason}")

    tool_metrics = result.metrics.tool_metrics.get(
        "get_product_stock"
    )

    if tool_metrics is None:
        print("Tool execution: NOT DETECTED")
        raise RuntimeError("The agent did not call the inventory tool.")

    print(f"Successful calls: {tool_metrics.success_count}")

    if tool_metrics.success_count < 1:
        raise RuntimeError("The inventory tool did not succeed.")

    print("Tool execution: VERIFIED")


if __name__ == "__main__":
    main()
