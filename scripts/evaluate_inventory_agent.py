"""Evaluate SQLite-backed Strands inventory tool calls."""

import time

from unittest.mock import patch

from order_assistant.agents.inventory import create_inventory_agent
from order_assistant.tools import inventory_tools


TEST_CASES = [
    {
        "name": "English inventory request",
        "message": "How many units of PS-100 are available?",
        "sku": "PS-100",
        "status": "FOUND",
        "stock": 48,
    },
    {
        "name": "Finnish inventory request",
        "message": "Kuinka monta HMI-070-tuotetta on varastossa?",
        "sku": "HMI-070",
        "status": "FOUND",
        "stock": 5,
    },
    {
        "name": "High stock quantity",
        "message": "Check the available stock for BR-6204.",
        "sku": "BR-6204",
        "status": "FOUND",
        "stock": 180,
    },
    {
        "name": "Out-of-stock product",
        "message": "Is product BV-050 currently available?",
        "sku": "BV-050",
        "status": "FOUND",
        "stock": 0,
    },
    {
        "name": "Unknown product",
        "message": "Check inventory for product XYZ-999.",
        "sku": "XYZ-999",
        "status": "NOT_FOUND",
        "stock": None,
    },
]


def main() -> None:
    """Run inventory agent evaluation cases sequentially."""

    passed = 0
    total_time = 0.0

    original_lookup = inventory_tools.lookup_stock

    print("=== INVENTORY AGENT EVALUATION ===")

    for index, case in enumerate(TEST_CASES, start=1):
        print("\n" + "=" * 65)
        print(f"Test {index}: {case['name']}")
        print("=" * 65)

        print(f"Customer: {case['message']}")

        agent = create_inventory_agent()

        calls = []

        def observed_lookup(product_id: str) -> dict:
            """Record the real lookup and its actual database result."""

            result = original_lookup(product_id)

            calls.append(
                {
                    "product_id": product_id,
                    "result": result,
                }
            )

            return result

        start = time.perf_counter()

        try:
            with patch.object(
                inventory_tools,
                "lookup_stock",
                side_effect=observed_lookup,
            ):
                result = agent(
                    case["message"],
                    limits={"turns": 4},
                )

        except Exception as error:
            elapsed = time.perf_counter() - start
            total_time += elapsed

            print(f"Execution error: {type(error).__name__}: {error}")
            print(f"Elapsed time: {elapsed:.2f} seconds")
            print("Tool evaluation: FAIL")

            continue

        elapsed = time.perf_counter() - start
        total_time += elapsed

        print("\n--- Agent response ---")
        print(str(result))

        metrics = result.metrics.tool_metrics.get(
            "get_product_stock"
        )

        successful_calls = (
            metrics.success_count if metrics else 0
        )

        verified = (
            len(calls) == 1
            and successful_calls == 1
            and calls[0]["product_id"].strip().upper() == case["sku"]
            and calls[0]["result"]["status"] == case["status"]
            and calls[0]["result"].get("available_stock") == case["stock"]
            and calls[0]["result"]["source"] == "sqlite_inventory"
        )

        if verified:
            passed += 1

        print("\n--- Verification ---")
        print(f"Expected SKU: {case['sku']}")
        print(f"Expected stock: {case['stock']}")
        print(f"Expected status: {case['status']}")
        print(f"Observed database lookups: {len(calls)}")
        print(f"Successful SDK calls: {successful_calls}")
        print(f"Stop reason: {result.stop_reason}")
        print(f"Elapsed time: {elapsed:.2f} seconds")
        print(f"Tool evaluation: {'PASS' if verified else 'FAIL'}")

    print("\n" + "=" * 65)
    print("INVENTORY EVALUATION SUMMARY")
    print("=" * 65)

    print(f"Total cases: {len(TEST_CASES)}")
    print(f"Verified tool executions: {passed}/{len(TEST_CASES)}")
    print(f"Total execution time: {total_time:.2f} seconds")
    print(f"Average execution time: {total_time / len(TEST_CASES):.2f} seconds")

    print("Final response accuracy requires separate review.")


if __name__ == "__main__":
    main()
