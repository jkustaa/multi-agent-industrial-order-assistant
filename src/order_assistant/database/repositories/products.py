"""Read-only product identification and candidate retrieval."""

from pathlib import Path
from unicodedata import normalize

from order_assistant.database.connection import (
    DATABASE_PATH,
    get_connection,
)


def _search_key(value: str) -> str:
    """Normalize Unicode, letter case and whitespace."""

    normalized = normalize("NFC", value)

    return " ".join(normalized.casefold().split())


class ProductRepository:
    """Search active products by SKU, official name or alias."""

    def __init__(
        self,
        database_path: Path = DATABASE_PATH,
    ) -> None:
        self.database_path = database_path

    def search(self, query: str) -> dict:
        """Return matching products without selecting between candidates."""

        if not isinstance(query, str):
            raise TypeError("Product query must be a string.")

        if not query.strip():
            raise ValueError("Product query cannot be empty.")

        if len(query) > 160:
            raise ValueError("Product query exceeds the current limit.")

        target = _search_key(query)

        sql = """
            SELECT
                p.sku,
                p.name,
                p.unit,
                p.description
            FROM products AS p
            WHERE p.is_active = 1
              AND (
                  search_key(p.sku) = :term
                  OR search_key(p.name) = :term
                  OR EXISTS (
                      SELECT 1
                      FROM product_aliases AS a
                      WHERE a.product_id = p.id
                        AND search_key(a.alias) = :term
                  )
              )
            ORDER BY p.sku
        """

        with get_connection(
            self.database_path,
            read_only=True,
        ) as connection:

            connection.create_function(
                "search_key",
                1,
                _search_key,
                deterministic=True,
            )

            rows = connection.execute(
                sql,
                {"term": target},
            ).fetchall()

        candidates = [
            dict(row)
            for row in rows
        ]

        count = len(candidates)

        if count == 0:
            status = "NOT_FOUND"

        elif count == 1:
            status = "UNIQUE"

        else:
            status = "AMBIGUOUS"

        return {
            "query": query,
            "normalized_query": target,
            "status": status,
            "candidate_count": count,
            "candidates": candidates,
            "source": "sqlite:products,product_aliases",
        }
