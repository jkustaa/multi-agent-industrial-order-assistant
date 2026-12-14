"""Read-only inventory tools for industrial products."""

from strands import tool


INVENTORY = {
    "PS-100": {
        "name": "Pressure Sensor 0-10 bar",
        "stock": 48,
    },
    "PS-200": {
        "name": "Pressure Sensor 0-25 bar",
        "stock": 12,
    },
    "EM-150": {
        "name": "Electric Motor 1.5 kW",
        "stock": 8,
    },
    "EM-300": {
        "name": "Electric Motor 3.0 kW",
        "stock": 3,
    },
    "BV-025": {
        "name": "Ball Valve DN25",
        "stock": 75,
    },
    "BV-050": {
        "name": "Ball Valve DN50",
        "stock": 0,
    },
}


def lookup_stock(product_id: str) -> dict:
    """Look up inventory data for a product identifier."""

    normalized_id = product_id.strip().upper()

    product = INVENTORY.get(normalized_id)

    if product is None:
        return {
            "status": "NOT_FOUND",
            "product_id": normalized_id,
        }

    return {
        "status": "FOUND",
        "product_id": normalized_id,
        "product_name": product["name"],
        "available_stock": product["stock"],
        "unit": "pcs",
        "source": "demo_inventory",
    }


@tool
def get_product_stock(product_id: str) -> dict:
    """Retrieve the current stock quantity for a product.

    Use this tool when a customer asks about product availability
    or inventory quantities using a product identifier.

    Args:
        product_id: Exact product identifier, such as PS-100 or EM-150.

    Returns:
        Inventory information or a NOT_FOUND status.
    """

    print(f"\n[TOOL CALL] get_product_stock(product_id={product_id!r})")

    result = lookup_stock(product_id)

    print(f"[TOOL RESULT] {result}")

    return result
