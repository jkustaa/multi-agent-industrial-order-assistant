"""Initialize and inspect the industrial SQLite database."""

from order_assistant.database.connection import (
    DATABASE_PATH,
    get_connection,
    initialize_database,
)


EXPECTED_TABLES = {
    "customers",
    "product_categories",
    "products",
    "product_aliases",
    "prices",
    "inventory",
    "discount_rules",
    "orders",
    "order_items",
    "deliveries",
    "audit_events",
}


def main() -> None:
    """Initialize the database and verify its structure."""

    print("=== DATABASE INITIALIZATION ===")
    print(f"Database: {DATABASE_PATH}")

    initialize_database()

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        ).fetchall()

        tables = {row["name"] for row in rows}

        print("\n=== DATABASE TABLES ===")

        for table in sorted(tables):
            print(f"  - {table}")

        missing_tables = EXPECTED_TABLES - tables

        if missing_tables:
            raise RuntimeError(
                f"Missing tables: {sorted(missing_tables)}"
            )

        foreign_keys = connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0]

        query_only = connection.execute(
            "PRAGMA query_only"
        ).fetchone()[0]

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchall()

        foreign_key_errors = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        print("\n=== DATABASE CHECKS ===")
        print(f"Table count: {len(tables)}")
        print(f"Foreign keys enabled: {bool(foreign_keys)}")
        print(f"Read-only mode: {bool(query_only)}")
        print(f"Integrity: {integrity[0][0]}")
        print(f"Foreign key violations: {len(foreign_key_errors)}")

        if not foreign_keys:
            raise RuntimeError("Foreign key enforcement is disabled")

        if not query_only:
            raise RuntimeError("Read-only verification failed")

        if len(integrity) != 1 or integrity[0][0] != "ok":
            raise RuntimeError("Database integrity check failed")

        if foreign_key_errors:
            raise RuntimeError("Foreign key violations detected")

    print("\nDatabase initialization successful.")


if __name__ == "__main__":
    main()
