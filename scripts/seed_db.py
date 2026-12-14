"""Populate an empty development database with synthetic industrial data."""

from order_assistant.database.connection import (
    DATABASE_PATH,
    get_connection,
)

from order_assistant.database.seed_data import (
    CATEGORIES,
    CUSTOMERS,
    DISCOUNT_RULES,
    PRODUCTS,
)


EXPECTED_COUNTS = {
    "product_categories": 10,
    "products": 30,
    "product_aliases": 120,
    "prices": 30,
    "inventory": 30,
    "customers": 10,
    "discount_rules": 6,
}


def get_counts(connection) -> dict[str, int]:
    """Count rows in the fixed set of seed tables."""

    return {
        table: connection.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]
        for table in EXPECTED_COUNTS
    }


def seed_database() -> None:
    """Insert synthetic data into an empty database."""

    if not DATABASE_PATH.is_file():
        raise FileNotFoundError(
            "Database not found. Run scripts/init_db.py first."
        )

    with get_connection(read_only=False) as connection:
        connection.execute("BEGIN IMMEDIATE")

        existing_counts = get_counts(connection)

        if any(existing_counts.values()):
            print("Existing data detected. No data was modified.")

            for table, count in existing_counts.items():
                print(f"{table}: {count}")

            if existing_counts != EXPECTED_COUNTS:
                print("Existing row counts differ from the seed dataset.")

            return

        print("Inserting product categories...")

        connection.executemany(
            """
            INSERT INTO product_categories (
                category_code,
                name
            )
            VALUES (?, ?)
            """,
            CATEGORIES,
        )

        category_ids = {
            row["category_code"]: row["id"]
            for row in connection.execute(
                "SELECT id, category_code FROM product_categories"
            )
        }

        print("Inserting customers...")

        connection.executemany(
            """
            INSERT INTO customers (
                customer_code,
                company_name,
                contact_name,
                email,
                street_address,
                postal_code,
                city
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            CUSTOMERS,
        )

        customer_ids = {
            row["customer_code"]: row["id"]
            for row in connection.execute(
                "SELECT id, customer_code FROM customers"
            )
        }

        print("Inserting products, aliases, prices and inventory...")

        for product in PRODUCTS:
            (
                sku,
                category,
                name,
                price,
                physical,
                reserved,
                fi_name,
                fi_inflected,
                en_name,
                en_plural,
            ) = product

            cursor = connection.execute(
                """
                INSERT INTO products (
                    sku,
                    category_id,
                    name
                )
                VALUES (?, ?, ?)
                """,
                (sku, category_ids[category], name),
            )

            product_id = cursor.lastrowid

            connection.execute(
                """
                INSERT INTO prices (
                    product_id,
                    unit_price_cents,
                    valid_from
                )
                VALUES (?, ?, ?)
                """,
                (product_id, price, "2026-01-01"),
            )

            connection.execute(
                """
                INSERT INTO inventory (
                    product_id,
                    quantity_on_hand,
                    quantity_reserved
                )
                VALUES (?, ?, ?)
                """,
                (product_id, physical, reserved),
            )

            aliases = [
                (product_id, fi_name, "fi"),
                (product_id, fi_inflected, "fi"),
                (product_id, en_name, "en"),
                (product_id, en_plural, "en"),
            ]

            connection.executemany(
                """
                INSERT INTO product_aliases (
                    product_id,
                    alias,
                    language
                )
                VALUES (?, ?, ?)
                """,
                aliases,
            )

        print("Inserting discount rules...")

        for customer, category, minimum, discount in DISCOUNT_RULES:
            customer_id = (
                customer_ids[customer]
                if customer is not None
                else None
            )

            category_id = (
                category_ids[category]
                if category is not None
                else None
            )

            connection.execute(
                """
                INSERT INTO discount_rules (
                    customer_id,
                    category_id,
                    minimum_quantity,
                    discount_bps
                )
                VALUES (?, ?, ?, ?)
                """,
                (customer_id, category_id, minimum, discount),
            )

        actual_counts = get_counts(connection)

        if actual_counts != EXPECTED_COUNTS:
            raise RuntimeError(
                f"Unexpected row counts: {actual_counts}"
            )

        violations = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if violations:
            raise RuntimeError(
                f"Foreign key violations: {len(violations)}"
            )

        print("\n=== INSERTED RECORDS ===")

        for table, count in actual_counts.items():
            print(f"{table}: {count}")

    print("\nDatabase seeding completed successfully.")


if __name__ == "__main__":
    seed_database()
