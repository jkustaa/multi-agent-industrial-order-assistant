"""Evaluate live quotation availability against the seeded inventory."""

from time import perf_counter

from order_assistant.workflows.order_workflow import check_quotation


# Each row contains SKU, requested, available, shortage and line status.

CASES = [
    (
        "Exact stock",
        "AVAILABLE",
        [
            ("PS-100", 48, 48, 0, "AVAILABLE"),
        ],
    ),
    (
        "One short",
        "SHORTAGE",
        [
            ("PS-100", 49, 48, 1, "SHORTAGE"),
        ],
    ),
    (
        "Unknown product",
        "REVIEW_REQUIRED",
        [
            ("UNKNOWN-999", 2, None, None, "NOT_FOUND"),
        ],
    ),
    (
        "Mixed stock",
        "SHORTAGE",
        [
            ("EM-150", 2, 8, 0, "AVAILABLE"),
            ("BV-050", 3, 0, 3, "SHORTAGE"),
        ],
    ),
    (
        "Review priority",
        "REVIEW_REQUIRED",
        [
            ("PS-100", 50, 48, 2, "SHORTAGE"),
            ("UNKNOWN-999", 2, None, None, "NOT_FOUND"),
        ],
    ),
]


def evaluate(overall, expected):
    """Run a complete quotation workflow and verify its results."""

    items = " and ".join(
        f"{row[1]} units of {row[0]}"
        for row in expected
    )

    message = (
        f"Please provide a quotation for {items}. "
        "Delivery to Tampere."
    )

    result = check_quotation(message)

    actual = []

    for line in result["lines"]:

        run = line["execution"]

        if (
            line["source"],
            run["tool"],
            run["successful_calls"],
            run["stop_reason"],
        ) != (
            "sqlite_inventory",
            "get_product_stock",
            1,
            "end_turn",
        ):
            raise AssertionError(
                f"Unexpected lookup: {line}"
            )

        actual.append(
            (
                line["product_id"],
                line["requested"],
                line["available"],
                line["shortage"],
                line["status"],
            )
        )

    observed = (
        result["request_type"],
        result["delivery_city"],
        result["availability"],
        actual,
    )

    wanted = (
        "QUOTATION",
        "Tampere",
        overall,
        expected,
    )

    if observed != wanted:
        raise AssertionError(
            f"Expected {wanted}, got {observed}"
        )

    print("\n=== VERIFIED RESULT ===")

    for row in actual:
        print(
            f"Product: {row[0]} | "
            f"Requested: {row[1]} | "
            f"Available: {row[2]} | "
            f"Shortage: {row[3]} | "
            f"Status: {row[4]}"
        )

    print(f"Overall availability: {result['availability']}")

    print(
        f"Workflow duration: "
        f"{result['elapsed_seconds']:.2f} seconds"
    )


def main():
    """Execute the complete workflow evaluation suite."""

    start = perf_counter()
    failures = []

    for index, (name, overall, expected) in enumerate(
        CASES,
        start=1,
    ):

        print("\n" + "=" * 70)
        print(f"TEST {index}/{len(CASES)}: {name}")
        print("=" * 70)

        try:
            evaluate(overall, expected)

        except Exception as error:
            failures.append(name)

            print(f"\nFAIL: {name}")
            print(f"Error type: {type(error).__name__}")
            print(f"Error message: {error}")

        else:
            print(f"\nPASS: {name}")

    elapsed = perf_counter() - start

    passed = len(CASES) - len(failures)

    print("\n" + "=" * 70)
    print("END-TO-END MULTI-AGENT WORKFLOW EVALUATION")
    print("=" * 70)

    print(f"Passed: {passed}/{len(CASES)}")
    print(f"Failed: {len(failures)}/{len(CASES)}")
    print(f"Success rate: {passed / len(CASES) * 100:.1f}%")
    print(f"Total time: {elapsed:.2f} seconds")

    if failures:
        print("\nFailed cases:")

        for name in failures:
            print(f"- {name}")

        raise SystemExit(1)


if __name__ == "__main__":
    main()
