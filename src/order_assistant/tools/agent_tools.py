"""Specialized Strands agents exposed as callable tools."""

import time

from strands import tool

from order_assistant.agents.inventory import create_inventory_agent


@tool
def ask_inventory_agent(product_id: str) -> str:
    """Delegate a product availability request to the inventory agent.

    Use this tool when a customer asks about stock quantities
    or availability for a specific industrial product.

    Args:
        product_id: Exact product identifier, such as PS-100 or EM-150.

    Returns:
        An inventory response produced by the specialized inventory agent.
    """

    normalized_id = product_id.strip().upper()

    if not normalized_id:
        raise ValueError("A product identifier is required.")

    if len(normalized_id) > 32:
        raise ValueError("Product identifier is too long.")

    if not normalized_id.isascii() or not all(
        char.isalnum() or char == "-"
        for char in normalized_id
    ):
        raise ValueError("Invalid product identifier.")

    print("\n" + "=" * 60)
    print("[DELEGATION] Orchestrator -> Inventory Agent")
    print(f"[DELEGATION INPUT] Product ID: {normalized_id}")
    print("=" * 60)

    inventory_agent = create_inventory_agent()

    request = (
        f"Check the current available stock for product "
        f"{normalized_id}. Use the inventory tool."
    )

    start_time = time.perf_counter()

    result = inventory_agent(
        request,
        limits={"turns": 4},
    )

    elapsed_time = time.perf_counter() - start_time

    metrics = result.metrics.tool_metrics.get(
        "get_product_stock"
    )

    successful_calls = (
        metrics.success_count if metrics else 0
    )

    print("\n[INVENTORY AGENT COMPLETED]")
    print(f"Execution time: {elapsed_time:.2f} seconds")
    print(f"Inventory tool calls: {successful_calls}")
    print(f"Stop reason: {result.stop_reason}")
    print(f"Response: {str(result)}")

    if successful_calls < 1:
        raise RuntimeError(
            "Inventory agent did not complete a successful stock lookup."
        )

    if result.stop_reason != "end_turn":
        raise RuntimeError(
            "Inventory agent did not finish normally."
        )

    response = str(result).strip()

    if not response:
        raise RuntimeError(
            "Inventory agent returned an empty response."
        )

    print("[RETURN] Inventory Agent -> Orchestrator")
    print("=" * 60)

    return response


def create_order_intake_tool(customer_message: str):
    """Create an order intake tool bound to the original customer message."""

    from order_assistant.agents.order_intake import (
        create_order_intake_agent,
    )

    @tool
    def ask_order_intake_agent() -> str:
        """Analyze the original customer order or quotation request.

        Use this tool when the customer wants to place an order,
        requests a quotation or provides a list of products to purchase.

        The original customer message is supplied automatically.

        Returns:
            Extracted order information from the order intake agent.
        """

        print("\n" + "=" * 60)
        print("[DELEGATION] Orchestrator -> Order Intake Agent")
        print("[INPUT] Original customer message")
        print("=" * 60)

        intake_agent = create_order_intake_agent()

        start_time = time.perf_counter()

        result = intake_agent(
            customer_message,
            limits={"turns": 3},
        )

        elapsed_time = time.perf_counter() - start_time

        response = str(result).strip()

        print("\n[ORDER INTAKE AGENT COMPLETED]")
        print(f"Execution time: {elapsed_time:.2f} seconds")
        print(f"Stop reason: {result.stop_reason}")
        print(f"Response:\n{response}")

        if result.stop_reason != "end_turn":
            raise RuntimeError(
                "Order intake agent did not finish normally."
            )

        if not response:
            raise RuntimeError(
                "Order intake agent returned an empty response."
            )

        print("[RETURN] Order Intake Agent -> Orchestrator")
        print("=" * 60)

        return response

    return ask_order_intake_agent
