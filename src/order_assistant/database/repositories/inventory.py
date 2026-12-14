"""Read-only inventory repository for SQLite."""

from dataclasses import dataclass
from pathlib import Path

from order_assistant.database.connection import (
    DATABASE_PATH,
    get_connection,
)


@dataclass(frozen=True, slots=True)
class InventoryRecord:
    """Represent a single inventory record."""

    product_id: int
    sku: str
    product_name: str
    quantity_on_hand: int
    quantity_reserved: int
    available_stock: int
    unit: str


class InventoryRepository:
    """Provide read-only access to product inventory."""

    def __init__(
        self,
        database_path: Path = DATABASE_PATH,
    ) -> None:
        self.database_path = database_path

    def get_stock(self, sku: str) -> InventoryRecord | None:
        """Return inventory information for an active product."""

        normalized_sku = sku.strip().upper()

        if not normalized_sku:
            return None

        query = """
            SELECT
                p.id AS product_id,
                p.sku,
                p.name AS product_name,
                i.quantity_on_hand,
                i.quantity_reserved,
                i.available_stock,
                p.unit
            FROM products AS p
            LEFT JOIN inventory AS i
                ON i.product_id = p.id
            WHERE p.sku = ?
              AND p.is_active = 1
        """

        with get_connection(self.database_path) as connection:
            row = connection.execute(
                query,
                (normalized_sku,),
            ).fetchone()

        if row is None:
            return None

        if row["available_stock"] is None:
            raise RuntimeError(
                f"Inventory record missing for product {row['sku']}"
            )

        return InventoryRecord(
            product_id=row["product_id"],
            sku=row["sku"],
            product_name=row["product_name"],
            quantity_on_hand=row["quantity_on_hand"],
            quantity_reserved=row["quantity_reserved"],
            available_stock=row["available_stock"],
            unit=row["unit"],
        )

    def list_low_stock(
        self,
        threshold: int = 5,
    ) -> list[InventoryRecord]:
        """Return active products at or below the stock threshold."""

        if type(threshold) is not int or threshold < 0:
            raise ValueError(
                "Stock threshold must be a non-negative integer."
            )

        query = """
            SELECT
                p.id AS product_id,
                p.sku,
                p.name AS product_name,
                i.quantity_on_hand,
                i.quantity_reserved,
                i.available_stock,
                p.unit
            FROM products AS p
            JOIN inventory AS i
                ON i.product_id = p.id
            WHERE p.is_active = 1
              AND i.available_stock <= ?
            ORDER BY i.available_stock ASC, p.sku ASC
        """

        with get_connection(self.database_path) as connection:
            rows = connection.execute(
                query,
                (threshold,),
            ).fetchall()

        return [
            InventoryRecord(
                product_id=row["product_id"],
                sku=row["sku"],
                product_name=row["product_name"],
                quantity_on_hand=row["quantity_on_hand"],
                quantity_reserved=row["quantity_reserved"],
                available_stock=row["available_stock"],
                unit=row["unit"],
            )
            for row in rows
        ]
