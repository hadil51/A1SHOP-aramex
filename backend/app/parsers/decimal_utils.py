from decimal import Decimal, ROUND_HALF_UP

THREE_PLACES = Decimal("0.001")


def to_decimal(value: str | Decimal | None) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, Decimal):
        return value.quantize(THREE_PLACES, rounding=ROUND_HALF_UP)
    cleaned = str(value).strip().replace(",", "")
    return Decimal(cleaned).quantize(THREE_PLACES, rounding=ROUND_HALF_UP)


def decimal_to_str(value: Decimal | None) -> str | None:
    if value is None:
        return None
    return f"{value.quantize(THREE_PLACES, rounding=ROUND_HALF_UP):f}"
