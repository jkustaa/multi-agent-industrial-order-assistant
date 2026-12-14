"""Read-only availability checks for supported quotation requests."""

import json
from time import perf_counter

from order_assistant.agents.orchestrator import process_request
from order_assistant.workflows.intake_validation import verified_lines
from order_assistant.workflows.inventory_workflow import retrieve_inventory


def check_quotation(message: str) -> dict:
    """Process a quotation request through multiple specialized agents."""

    started = perf_counter()

    print("\n" + "=" * 70)
    print("MULTI-AGENT INDUSTRIAL ORDER ASSISTANT")
    print("=" * 70)

    print("\n[STEP 1/4] Processing customer request")

    intake = process_request(message)

    expected = {
        "ask_inventory_agent": 0,
        "ask_order_intake_agent": 1,
    }

    if (
        intake["stop_reason"] != "end_turn"
        or intake["delegations"] != expected
    ):
        raise RuntimeError(
            "Unexpected intake routing or termination."
        )

    print("\n[STEP 2/4] Validating extracted order lines")

    lines = verified_lines(
        message,
        intake["response"],
    )

    if not lines:
        raise ValueError("No verified order lines.")

    print(f"Verified order lines: {len(lines)}")

    for sku, quantity in lines:
        print(f"Product: {sku} | Requested: {quantity}")

    print("\n[STEP 3/4] Checking product availability")

    rows = []
    statuses = set()

    for sku, quantity in lines:

        lookup = retrieve_inventory(sku)

        stock = lookup["inventory"]

        if stock["product_id"] != sku:
            raise ValueError("Inventory SKU mismatch.")

        if stock["status"] == "NOT_FOUND":

            available = None
            shortage = None
            status = "NOT_FOUND"

        elif stock["status"] == "FOUND":

            available = stock["available_stock"]

            shortage = max(0, quantity - available)

            status = "SHORTAGE" if shortage else "AVAILABLE"

        else:
            raise ValueError("Unexpected stock status.")

        statuses.add(status)

        rows.append(
            {
                "product_id": sku,
                "product_name": stock.get("product_name"),
                "requested": quantity,
                "available": available,
                "shortage": shortage,
                "status": status,
                "unit": stock.get("unit"),
                "source": stock["source"],
                "execution": lookup["execution"],
            }
        )

    print("\n[STEP 4/4] Building availability summary")

    if "NOT_FOUND" in statuses:
        overall = "REVIEW_REQUIRED"

    elif "SHORTAGE" in statuses:
        overall = "SHORTAGE"

    else:
        overall = "AVAILABLE"

    delivery_city = (
        message.strip()
        .removesuffix(".")
        .rsplit(" ", 1)[-1]
    )

    return {
        "request_type": "QUOTATION",
        "delivery_city": delivery_city,
        "availability": overall,
        "lines": rows,
        "intake": intake,
        "elapsed_seconds": round(perf_counter() - started, 2),
    }


def print_summary(result: dict) -> None:
    """Display a human-readable quotation availability summary."""

    print("\n" + "=" * 80)
    print("QUOTATION AVAILABILITY SUMMARY")
    print("=" * 80)

    print(f"Request type: {result['request_type']}")
    print(f"Delivery city: {result['delivery_city']}")
    print(f"Product lines: {len(result['lines'])}")
    print(f"Overall availability: {result['availability']}")

    print("\n" + "-" * 80)

    print(
        f"{'Product':<15}"
        f"{'Requested':>12}"
        f"{'Available':>12}"
        f"{'Shortage':>12}"
        f"{'Status':>22}"
    )

    print("-" * 80)

    for line in result["lines"]:

        available = (
            line["available"]
            if line["available"] is not None
            else "N/A"
        )

        shortage = (
            line["shortage"]
            if line["shortage"] is not None
            else "N/A"
        )

        print(
            f"{line['product_id']:<15}"
            f"{line['requested']:>12}"
            f"{available:>12}"
            f"{shortage:>12}"
            f"{line['status']:>22}"
        )

    print("-" * 80)

    print("\n=== EXECUTION METRICS ===")

    print(
        "Order intake delegations: "
        f"{result['intake']['delegations']['ask_order_intake_agent']}"
    )

    inventory_calls = sum(
        line["execution"]["successful_calls"]
        for line in result["lines"]
    )

    print(f"Inventory tool calls: {inventory_calls}")

    print(
        "Intake duration: "
        f"{result['intake']['elapsed_seconds']:.2f} seconds"
    )

    print(
        "Total workflow duration: "
        f"{result['elapsed_seconds']:.2f} seconds"
    )

    print("\nInventory reservation: NOT PERFORMED")
    print("Order approval: NOT PERFORMED")
    print("Database writes: NONE")


def main() -> None:
    """Run the first complete quotation availability workflow."""

    message = (
        "Please provide a quotation for 10 units of PS-100 "
        "and 2 units of EM-150. Delivery to Tampere."
    )

    result = check_quotation(message)

    print_summary(result)

    print("\n=== STRUCTURED WORKFLOW RESULT ===")

    print(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
