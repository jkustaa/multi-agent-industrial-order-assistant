"""Cross-check explicit quotation lines before inventory lookups."""

import re


SKU = r"[A-Z]{2,12}-[0-9]{3,4}"
QTY = r"[1-9][0-9]{0,5}"
CITY = r"[A-Za-zÄÖÅäöå-]+"

ROW = rf"-\s*({QTY})\s*\|\s*({SKU})"


def verified_lines(
    message: str,
    response: str,
) -> list[tuple[str, int]]:
    """Accept supported quotations with matching quantities and SKUs."""

    formats = [
        (
            "Please provide a quotation for ",
            " units of ",
            " and ",
            "Delivery to",
        ),
        (
            "Pyydän tarjouksen tuotteista ",
            " kpl ",
            " ja ",
            "Toimitus",
        ),
    ]

    for prefix, unit, joiner, delivery in formats:
        item = rf"({QTY}){unit}({SKU})"

        pattern = (
            rf"{prefix}({item}(?:{joiner}{item})*)"
            rf"\. {delivery} (?P<city>{CITY})\."
        )

        source = re.fullmatch(pattern, message.strip())

        if source:
            break

    else:
        raise ValueError(
            "Unsupported quotation format. Manual review required."
        )

    lines = [
        (sku, int(quantity))
        for quantity, sku in re.findall(item, source[1])
    ]

    if len({sku for sku, _ in lines}) != len(lines):
        raise ValueError(
            "Duplicate SKU. Manual review required."
        )

    output = re.fullmatch(
        rf"Request type:\s*-?\s*QUOTATION\s+Products:\s*"
        rf"({ROW}(?:\s+{ROW})*)"
        rf"\s+Delivery city:\s*-?\s*(?P<city>{CITY})"
        r"(?:\s+(?:Delivery time|Customer company|Contact email|"
        r"Complete delivery address):\s*-?\s*MISSING)*",
        response.strip(),
    )

    if not output:
        raise ValueError(
            "Incomplete or unexpected intake response."
        )

    extracted = [
        (sku, int(quantity))
        for quantity, sku in re.findall(ROW, output[1])
    ]

    if extracted != lines or output["city"] != source["city"]:
        raise ValueError(
            "Product, quantity or city mismatch."
        )

    return lines
