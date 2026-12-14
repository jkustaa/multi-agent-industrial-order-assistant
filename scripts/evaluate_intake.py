"""Evaluate the initial order intake agent against example requests."""

import re
import time

from order_assistant.agents.order_intake import create_order_intake_agent


TEST_CASES = [
    {
        "name": "Finnish quotation - Tampere",
        "message": (
            "Hei! Tarvitsisimme 15 paineanturia, "
            "3 sähkömoottoria ja 10 venttiiliä "
            "toimitettuna Tampereelle ensi viikon aikana. "
            "Voisitteko lähettää meille tarjouksen?"
        ),
        "expected_type": "QUOTATION",
        "expected_products": [
            (15, "paineanturia"),
            (3, "sähkömoottoria"),
            (10, "venttiiliä"),
        ],
    },
    {
        "name": "Finnish quotation - Vaasa",
        "message": (
            "Hei! Haluaisimme tarjouksen 8 lämpötila-anturista, "
            "4 taajuusmuuttajasta ja 20 laakerista. "
            "Toimitus Vaasaan kahden viikon sisällä. "
            "Yrityksemme on Arctic Manufacturing Oy. "
            "Sähköposti: purchasing@example.com"
        ),
        "expected_type": "QUOTATION",
        "expected_products": [
            (8, "lämpötila-anturista"),
            (4, "taajuusmuuttajasta"),
            (20, "laakerista"),
        ],
    },
    {
        "name": "Finnish confirmed order",
        "message": (
            "Tilaamme 7 relettä ja 12 sulaketta. "
            "Toimitus Helsinkiin."
        ),
        "expected_type": "ORDER",
        "expected_products": [
            (7, "relettä"),
            (12, "sulaketta"),
        ],
    },
    {
        "name": "English quotation",
        "message": (
            "Please provide a quotation for 25 proximity sensors "
            "and 5 hydraulic pumps. Delivery to Turku."
        ),
        "expected_type": "QUOTATION",
        "expected_products": [
            (25, "proximity sensors"),
            (5, "hydraulic pumps"),
        ],
    },
    {
        "name": "Availability inquiry",
        "message": (
            "Hei, onko teillä teollisuuspumppuja varastossa?"
        ),
        "expected_type": "UNKNOWN",
        "expected_products": [],
    },
]


def extract_request_type(response: str) -> str:
    """Extract a supported request type from the agent response."""

    pattern = (
        r"^[ \t]*Request type:[ \t]*"
        r"(?:\r?\n[ \t]*)?"
        r"(?:-[ \t]+)?"
        r"(QUOTATION|ORDER|UNKNOWN)"
        r"[ \t]*\r?$"
    )

    matches = re.findall(
        pattern,
        response.replace("*", ""),
        re.IGNORECASE | re.MULTILINE,
    )

    if len(matches) != 1:
        return "INVALID"

    return matches[0].upper()


def contains_product(
    response: str,
    quantity: int,
    description: str,
) -> bool:
    """Check for an exact quantity and description pair."""

    pattern = (
        rf"^\s*[-*]?\s*(?:Quantity\s*:?\s*)?"
        rf"{quantity}\s*\|\s*{re.escape(description)}\s*$"
    )

    return re.search(pattern, response, re.MULTILINE) is not None


def main() -> None:
    """Run all evaluation cases sequentially."""

    correct_types = 0
    correct_products = 0
    total_products = 0
    total_time = 0.0

    print("=== ORDER INTAKE EVALUATION ===")

    for index, case in enumerate(TEST_CASES, start=1):
        print("\n" + "=" * 60)
        print(f"Test {index}: {case['name']}")
        print("=" * 60)

        agent = create_order_intake_agent()

        start = time.perf_counter()
        result = agent(case["message"])
        elapsed = time.perf_counter() - start

        response = str(result)
        total_time += elapsed

        print(response)

        actual_type = extract_request_type(response)
        expected_type = case["expected_type"]

        type_correct = actual_type == expected_type

        if type_correct:
            correct_types += 1

        print("\n--- Evaluation ---")
        print(f"Expected type: {expected_type}")
        print(f"Actual type: {actual_type}")
        print(f"Classification: {'PASS' if type_correct else 'FAIL'}")

        for quantity, product in case["expected_products"]:
            total_products += 1

            found = contains_product(response, quantity, product)

            if found:
                correct_products += 1

            status = "PASS" if found else "FAIL"
            print(f"{quantity} x {product}: {status}")

        print(f"Elapsed time: {elapsed:.2f} seconds")
        print(f"Stop reason: {result.stop_reason}")

    print("\n" + "=" * 60)
    print("EVALUATION SUMMARY")
    print("=" * 60)

    print(f"Test cases: {len(TEST_CASES)}")

    print(
        f"Correct classifications: "
        f"{correct_types}/{len(TEST_CASES)}"
    )

    print(
        f"Exact product matches: "
        f"{correct_products}/{total_products}"
    )

    print(f"Total inference time: {total_time:.2f} seconds")

    print(
        f"Average inference time: "
        f"{total_time / len(TEST_CASES):.2f} seconds"
    )


if __name__ == "__main__":
    main()
