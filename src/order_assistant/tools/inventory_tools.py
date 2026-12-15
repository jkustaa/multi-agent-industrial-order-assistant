"""Read-only inventory tools backed by SQLite."""

from order_assistant.observability.activity import observe
from strands import tool

from order_assistant.database.repositories.inventory import (
    InventoryRepository,
)


def lookup_stock(product_id: str) -> dict:
    """Retrieve product availability from the SQLite inventory."""

    normalized_id = product_id.strip().upper()

    repository = InventoryRepository()

    record = repository.get_stock(normalized_id)

    if record is None:
        return {
            "status": "NOT_FOUND",
            "product_id": normalized_id,
            "source": "sqlite_inventory",
        }

    return {
        "status": "FOUND",
        "product_id": record.sku,
        "product_name": record.product_name,
        "available_stock": record.available_stock,
        "unit": record.unit,
        "source": "sqlite_inventory",
    }


@tool
def get_product_stock(product_id: str) -> dict:
    """Retrieve the current available stock for a product.

    Use this tool when a customer asks about inventory quantities
    or product availability using a product identifier.

    Args:
        product_id: Exact product identifier, such as PS-100 or EM-150.

    Returns:
        Verified product availability from the inventory database
        or a NOT_FOUND status.
    """

    print(
        f"\n[TOOL CALL] get_product_stock("
        f"product_id={product_id!r})"
    )

    result = observe("get_product_stock", lookup_stock, product_id)

    print(f"[TOOL RESULT] {result}")

    return result
