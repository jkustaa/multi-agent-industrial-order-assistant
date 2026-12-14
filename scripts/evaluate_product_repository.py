"""Evaluate deterministic product identification."""

from time import perf_counter

from order_assistant.database.repositories.products import (
    ProductRepository,
)


CASES = [
    ("PS-100", "UNIQUE", ["PS-100"]),
    ("ps-100", "UNIQUE", ["PS-100"]),
    ("  PS-100  ", "UNIQUE", ["PS-100"]),
    ("BR-6204", "UNIQUE", ["BR-6204"]),
    ("Pressure Sensor 0-10 bar", "UNIQUE", ["PS-100"]),
    ("Electric Motor 1.5 kW", "UNIQUE", ["EM-150"]),
    ("käyttöpaneeli", "UNIQUE", ["HMI-070"]),
    ("magneettiventtiili", "UNIQUE", ["SV-024"]),
    (
        "paineanturia",
        "AMBIGUOUS",
        ["PS-100", "PS-200", "PS-300"],
    ),
    (
        "pressure sensors",
        "AMBIGUOUS",
        ["PS-100", "PS-200", "PS-300"],
    ),
    (
        "PRESSURE    SENSORS",
        "AMBIGUOUS",
        ["PS-100", "PS-200", "PS-300"],
    ),
    (
        "SÄHKÖMOOTTORIA",
        "AMBIGUOUS",
        ["EM-150", "EM-300", "EM-550"],
    ),
    (
        "venttiiliä",
        "AMBIGUOUS",
        ["BV-025", "BV-050", "SV-024"],
    ),
    (
        "palloventtiili",
        "AMBIGUOUS",
        ["BV-025", "BV-050"],
    ),
    (
        "laakeri",
        "AMBIGUOUS",
        ["BR-6204", "BR-6205", "BR-6306"],
    ),
    ("UNKNOWN-999", "NOT_FOUND", []),
    ("nonexistent product", "NOT_FOUND", []),
    ("%", "NOT_FOUND", []),
    ("PS-100' OR '1'='1", "NOT_FOUND", []),
]


INVALID_INPUTS = [
    ("", ValueError),
    ("   ", ValueError),
    (None, TypeError),
    (123, TypeError),
    ("A" * 161, ValueError),
]


def main() -> None:

    repository = ProductRepository()

    passed = 0

    start = perf_counter()

    print("=" * 75)
    print("PRODUCT REPOSITORY EVALUATION")
    print("=" * 75)

    for query, expected_status, expected_skus in CASES:

        try:
            result = repository.search(query)

            actual_skus = [
                item["sku"]
                for item in result["candidates"]
            ]

            if result["status"] != expected_status:
                raise AssertionError(
                    f"Unexpected status: {result['status']}"
                )

            if actual_skus != expected_skus:
                raise AssertionError(
                    f"Expected {expected_skus}, got {actual_skus}"
                )

            if result["candidate_count"] != len(expected_skus):
                raise AssertionError("Candidate count mismatch.")

            if result["source"] != "sqlite:products,product_aliases":
                raise AssertionError("Unexpected data source.")

            print(
                f"PASS | {query!r} | "
                f"{result['status']} | {actual_skus}"
            )

            passed += 1

        except Exception as error:
            print(f"FAIL | {query!r} | {error}")

    print("\n=== INVALID INPUT VALIDATION ===")

    for query, expected_error in INVALID_INPUTS:

        try:
            repository.search(query)

        except expected_error:
            print(f"PASS | Rejected: {query!r}")
            passed += 1

        except Exception as error:
            print(f"FAIL | Unexpected exception: {error}")

        else:
            print(f"FAIL | Invalid query accepted: {query!r}")

    elapsed = perf_counter() - start

    total = len(CASES) + len(INVALID_INPUTS)

    print("\n" + "=" * 75)
    print("PRODUCT REPOSITORY EVALUATION SUMMARY")
    print("=" * 75)

    print(f"Passed: {passed}/{total}")
    print(f"Failed: {total - passed}/{total}")
    print(f"Success rate: {passed / total * 100:.1f}%")
    print(f"Total time: {elapsed:.4f} seconds")

    if passed != total:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
