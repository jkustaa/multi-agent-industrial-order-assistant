"""Retrieve verified inventory data through a Strands agent."""

import json
import re
import time

from strands.hooks import AfterToolsEvent, BeforeToolsEvent

from order_assistant.agents.inventory import create_inventory_agent


def validate_product_id(product_id: str) -> str:
    """Validate and normalize an industrial product identifier."""

    if not isinstance(product_id, str):
        raise TypeError("Product identifier must be a string.")

    normalized_id = product_id.strip().upper()

    if not re.fullmatch(r"[A-Z]{2,12}-[0-9]{3,4}", normalized_id):
        raise ValueError("Invalid product identifier format.")

    return normalized_id


def validate_inventory_result(
    record: dict,
    expected_product_id: str,
) -> None:
    """Validate the original inventory tool result."""

    if not isinstance(record, dict):
        raise ValueError("Inventory result must be a dictionary.")

    if record.get("product_id") != expected_product_id:
        raise ValueError("Inventory product identifier mismatch.")

    if record.get("source") != "sqlite_inventory":
        raise ValueError("Unexpected inventory data source.")

    status = record.get("status")

    if status not in {"FOUND", "NOT_FOUND"}:
        raise ValueError("Unexpected inventory status.")

    if status == "NOT_FOUND":
        return

    available_stock = record.get("available_stock")

    if type(available_stock) is not int:
        raise ValueError("Invalid inventory quantity type.")

    if available_stock < 0:
        raise ValueError("Negative inventory quantity.")

    for field in ("product_name", "unit"):
        value = record.get(field)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Invalid inventory field: {field}")


def retrieve_inventory(product_id: str) -> dict:
    """Retrieve original SQLite-backed data through an inventory agent."""

    sku = validate_product_id(product_id)

    agent = create_inventory_agent()

    records = []

    def before_tools(event: BeforeToolsEvent) -> None:
        """Allow exactly one lookup for the expected product."""

        calls = [
            block["toolUse"]
            for block in event.message["content"]
            if "toolUse" in block
        ]

        if len(calls) != 1:
            event.cancel = "Exactly one inventory lookup is required."
            return

        call = calls[0]

        if call["name"] != "get_product_stock":
            event.cancel = "Unexpected inventory tool."
            return

        if call["input"] != {"product_id": sku}:
            event.cancel = "Unexpected product identifier."
            return

        print(f"[HOOK] Authorized inventory lookup: {sku}")

    def after_tools(event: AfterToolsEvent) -> None:
        """Capture the original tool result and stop the agent loop."""

        event.end_turn = True

        for block in event.message["content"]:
            result = block.get("toolResult", {})

            if result.get("status") != "success":
                continue

            content = result.get("content", [])

            if len(content) != 1:
                continue

            text = content[0].get("text")

            if not isinstance(text, str):
                continue

            record = json.loads(text)

            records.append(record)

            print("[HOOK] Original inventory result captured.")

    agent.hooks.add_callback(BeforeToolsEvent, before_tools)
    agent.hooks.add_callback(AfterToolsEvent, after_tools)

    request = (
        f"Check available stock for {sku}. "
        "Use get_product_stock."
    )

    print("\n" + "=" * 65)
    print(f"[WORKFLOW] Inventory retrieval: {sku}")
    print("=" * 65)

    start_time = time.perf_counter()

    result = agent(
        request,
        limits={"turns": 2},
    )

    elapsed_time = time.perf_counter() - start_time

    metrics = result.metrics.tool_metrics.get(
        "get_product_stock"
    )

    successful_calls = (
        metrics.success_count if metrics else 0
    )

    if result.stop_reason != "end_turn":
        raise RuntimeError(
            "Inventory agent did not finish normally."
        )

    if successful_calls != 1:
        raise RuntimeError(
            "Expected exactly one successful inventory lookup."
        )

    if len(records) != 1:
        raise RuntimeError(
            "Expected exactly one captured inventory result."
        )

    record = records[0]

    validate_inventory_result(record, sku)

    print(f"[WORKFLOW] Product ID: {sku}")
    print(f"[WORKFLOW] Status: {record['status']}")
    print(f"[WORKFLOW] Tool calls: {successful_calls}")
    print(f"[WORKFLOW] Duration: {elapsed_time:.2f} seconds")
    print("[WORKFLOW] Inventory result verified.")

    return {
        "inventory": record,
        "execution": {
            "agent": "inventory_agent",
            "tool": "get_product_stock",
            "successful_calls": successful_calls,
            "elapsed_seconds": round(elapsed_time, 2),
            "stop_reason": result.stop_reason,
        },
    }


def main() -> None:
    """Demonstrate verified inventory retrieval."""

    result = retrieve_inventory("PS-100")

    print("\n=== VERIFIED INVENTORY RESULT ===")

    print(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
